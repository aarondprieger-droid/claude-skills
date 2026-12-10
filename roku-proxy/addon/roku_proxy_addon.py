"""mitmproxy addon for Roku QA proxying.

Runs under: mitmdump --mode reverse:http://127.0.0.1:9 --set connection_strategy=lazy -s <this file>
(started by scripts/rproxy.py, not by hand).

What it does
  1. Unwraps the app's "compose" URL form  http://<proxy>/;<original-url>  and
     retargets the request to the original URL. No certificate is needed on the
     device: the app talks plain HTTP to the proxy; mitmproxy does the TLS.
  2. Refuses clients that are not on the allowlist (this proxy is a relay).
  3. Applies rules from rules.json, re-read whenever the file changes, so rules
     can change between test cases without a restart.
  4. Appends one JSON line per flow to flows.jsonl. NEVER bodies or headers,
     only names, counts, status and timing.

State directory: $ROKU_PROXY_HOME (default ~/.roku-proxy)
  rules.json   written by rproxy.py rule ...
  flows.jsonl  one line per flow, plus {"mark": ...} lines
  allow.json   list of client IPs allowed to use the proxy
"""
import asyncio
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from mitmproxy import http

HOME = Path(os.environ.get("ROKU_PROXY_HOME") or (Path.home() / ".roku-proxy"))
RULES_FILE = HOME / "rules.json"
FLOWS_FILE = HOME / "flows.jsonl"
ALLOW_FILE = HOME / "allow.json"

PREFIX = re.compile(r"^/;(https?://.+)$", re.IGNORECASE)
GQL_NAME = re.compile(r"\b(?:query|mutation)\s+([A-Za-z_][A-Za-z0-9_]*)")
ROOT_FIELD = re.compile(r"\{\s*([A-Za-z_][A-Za-z0-9_]*)")


class _State:
    rules = []
    rules_mtime = None
    counts = {}
    allow = {"127.0.0.1", "::1"}
    allow_mtime = None


S = _State()


# ------------------------------------------------------------------ helpers

def _mtime(p: Path):
    try:
        return p.stat().st_mtime_ns
    except OSError:
        return None


def _reload():
    m = _mtime(RULES_FILE)
    if m != S.rules_mtime:
        S.rules_mtime = m
        S.counts = {}  # counters restart whenever the rule set changes
        try:
            S.rules = json.loads(RULES_FILE.read_text(encoding="utf-8")) if m else []
        except Exception:
            S.rules = []
    a = _mtime(ALLOW_FILE)
    if a != S.allow_mtime:
        S.allow_mtime = a
        try:
            S.allow = set(json.loads(ALLOW_FILE.read_text(encoding="utf-8")))
        except Exception:
            S.allow = {"127.0.0.1", "::1"}


def _client_ip(flow):
    peer = flow.client_conn.peername
    return peer[0] if peer else ""


def _op_info(flow):
    """(operation label or None, sorted top-level body keys, sorted variable names). Names only."""
    try:
        body = json.loads(flow.request.get_text() or "{}")
    except Exception:
        return None, None, None
    if isinstance(body, list) and body:
        body = body[0]
    if not isinstance(body, dict):
        return None, None, None
    vars_ = body.get("variables")
    var_names = sorted(vars_.keys()) if isinstance(vars_, dict) else None
    op = body.get("operationName")
    q = body.get("query")
    if not op and isinstance(q, str):
        m = GQL_NAME.search(q)
        if m:
            op = m.group(1)
        else:
            r = ROOT_FIELD.search(q)
            op = ("field:" + r.group(1)) if r else None
    return op, sorted(body.keys()), var_names


def _matches(rule, flow, op):
    m = rule.get("match", {})
    if "host" in m and m["host"].lower() not in flow.request.host.lower():
        return False
    if "method" in m and m["method"].upper() != flow.request.method:
        return False
    if "path_contains" in m and m["path_contains"] not in flow.request.path:
        return False
    if "op" in m and m["op"] != op:
        return False
    if "body_contains" in m and m["body_contains"] not in (flow.request.get_text() or ""):
        return False  # tests a constant in the request body; the body itself is never logged
    return True


def _pick_rule(flow, op):
    for rule in S.rules:
        if not _matches(rule, flow, op):
            continue
        rid = rule.get("id", "?")
        seen = S.counts.get(rid, 0)
        S.counts[rid] = seen + 1
        if seen < int(rule.get("after", 0) or 0):
            continue  # skip the first N matches
        times = rule.get("times")
        if times is not None and (seen - int(rule.get("after", 0) or 0)) >= int(times):
            continue  # applied N times already
        return rule
    return None


# ------------------------------------------------------------ JSON patching
_TOK = re.compile(r"\[[^\]]+\]|[^.\[\]]+")


def _targets(node, tok, last):
    """Keys of `node` that token `tok` selects."""
    if tok == "*":
        if isinstance(node, list):
            return list(range(len(node)))
        if isinstance(node, dict):
            return list(node.keys())
        return []
    if tok.startswith("["):  # [key=value] selector over a list of objects
        k, _, v = tok[1:-1].partition("=")
        if isinstance(node, list):
            return [i for i, it in enumerate(node) if isinstance(it, dict) and str(it.get(k)) == v]
        return []
    if isinstance(node, list):
        return [int(tok)] if tok.isdigit() and int(tok) < len(node) else []
    if isinstance(node, dict):
        return [tok] if (tok in node or last) else []
    return []


def _walk(node, toks, fn):
    tok, last = toks[0], len(toks) == 1
    keys = _targets(node, tok, last)
    if last:
        # delete higher list indexes first so earlier deletions don't shift later ones
        for k in sorted(keys, key=lambda x: (isinstance(x, int), x), reverse=True):
            fn(node, k)
        return
    for k in keys:
        _walk(node[k], toks[1:], fn)


def _patch_json(text, rewrite):
    try:
        doc = json.loads(text)
    except Exception:
        return text, False
    for item in rewrite.get("json_set", []):
        toks = _TOK.findall(item["path"])
        value = item.get("value")
        _walk(doc, toks, lambda c, k, v=value: c.__setitem__(k, v))
    for path in rewrite.get("json_delete", []):
        toks = _TOK.findall(path)

        def _del(c, k):
            if isinstance(c, dict):
                c.pop(k, None)
            elif isinstance(c, list) and k < len(c):
                del c[k]
        _walk(doc, toks, _del)
    return json.dumps(doc), True


# -------------------------------------------------------------------- hooks

async def request(flow: http.HTTPFlow) -> None:
    _reload()
    flow.metadata["t0"] = time.time()
    ip = _client_ip(flow)
    if ip not in S.allow:
        flow.metadata["blocked"] = True
        flow.response = http.Response.make(403, b"client not allowed", {"Content-Type": "text/plain"})
        return

    m = PREFIX.match(flow.request.path)
    if m:
        parts = urlsplit(m.group(1))
        flow.request.scheme = parts.scheme
        flow.request.host = parts.hostname
        flow.request.port = parts.port or (443 if parts.scheme == "https" else 80)
        flow.request.path = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
        flow.request.headers["Host"] = parts.netloc
        flow.metadata["unwrapped"] = True

    op, keys, var_names = _op_info(flow)
    flow.metadata["op"], flow.metadata["keys"], flow.metadata["vars"] = op, keys, var_names
    rule = _pick_rule(flow, op)
    if not rule:
        return
    flow.metadata["rule"] = rule.get("id", "?")
    flow.metadata["rule_def"] = rule

    if rule.get("drop"):
        _log(flow, "dropped")
        flow.kill()
        return
    resp = rule.get("respond")
    if resp:
        if rule.get("delay_ms"):
            await asyncio.sleep(rule["delay_ms"] / 1000.0)
            flow.metadata["delay_done"] = True
        body = resp.get("body", "")
        headers = dict(resp.get("headers", {}))
        if not isinstance(body, (str, bytes)):
            body = json.dumps(body)
            headers.setdefault("Content-Type", "application/json")
        flow.response = http.Response.make(int(resp.get("status", 200)), body, headers)


async def response(flow: http.HTTPFlow) -> None:
    rule = flow.metadata.get("rule_def")
    if rule and not flow.metadata.get("blocked"):
        rw = rule.get("rewrite")
        if rw and not rule.get("respond"):
            if "status" in rw:
                flow.response.status_code = int(rw["status"])
            if "body" in rw:
                body = rw["body"]
                if not isinstance(body, (str, bytes)):
                    body = json.dumps(body)
                flow.response.text = body if isinstance(body, str) else body.decode("utf-8", "replace")
            elif rw.get("json_set") or rw.get("json_delete"):
                new, ok = _patch_json(flow.response.get_text() or "", rw)
                if ok:
                    flow.response.text = new
        if rule.get("delay_ms") and not flow.metadata.get("delay_done"):
            await asyncio.sleep(rule["delay_ms"] / 1000.0)
    _log(flow, flow.response.status_code if flow.response else None)


def _log(flow, status):
    now = time.time()
    rec = {
        "ts": round(now, 3),
        "t": time.strftime("%H:%M:%S", time.localtime(now)),
        "client": _client_ip(flow),
        "method": flow.request.method,
        "host": flow.request.host,
        "path": flow.request.path.split("?")[0],
        "op": flow.metadata.get("op"),
        "keys": flow.metadata.get("keys") if flow.request.method == "POST" else None,
        "vars": flow.metadata.get("vars"),
        "status": status,
        "rule": flow.metadata.get("rule"),
        "unwrapped": bool(flow.metadata.get("unwrapped")),
        "blocked": bool(flow.metadata.get("blocked")),
        "ms": round((now - flow.metadata.get("t0", now)) * 1000),
    }
    try:
        with open(FLOWS_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except OSError:
        pass
