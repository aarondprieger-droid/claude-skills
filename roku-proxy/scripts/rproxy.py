#!/usr/bin/env python3
"""rproxy: control a local mitmproxy used to inspect and fault-inject a Roku QA build.

Usage (run with python; no third-party imports):
  rproxy.py start --device <roku-ip> [--port 8888] [--allow IP ...] [--lan-ip IP]
  rproxy.py status
  rproxy.py rule add --id R --op field:x [--host H] [--path-contains P] [--method M] [--body-contains TEXT]
                     [--status N [--body TEXT | --body-file F | --body-json JSON]]   (answer without calling upstream)
                     [--rewrite-status N] [--json-set PATH=VALUE ...] [--json-delete PATH ...]  (patch the real answer)
                     [--delay-ms N] [--drop] [--times N] [--after N]
  rproxy.py rule list | rule clear [ID]
  rproxy.py mark LABEL
  rproxy.py summary [--since-mark LABEL | --since-seconds N] [--op OP] [--host H] [--json]
  rproxy.py check-device <roku-ip> [--seconds 30]
  rproxy.py stop

State directory: $ROKU_PROXY_HOME, default ~/.roku-proxy
Exit codes: 0 ok, 2 bad usage/not running, 3 port in use, 4 start failed.
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("ROKU_PROXY_HOME") or (Path.home() / ".roku-proxy"))
STATE = HOME / "state.json"
RULES = HOME / "rules.json"
FLOWS = HOME / "flows.jsonl"
ALLOW = HOME / "allow.json"
LOG = HOME / "mitm.log"
ADDON = Path(__file__).resolve().parent.parent / "addon" / "roku_proxy_addon.py"
IS_WIN = os.name == "nt"


# ------------------------------------------------------------------ helpers
def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read_json(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(p, obj):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    os.replace(tmp, p)  # atomic, so the addon never reads a half-written file


def port_listening(port, host="127.0.0.1"):
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def port_owner(port):
    """Best-effort description of what holds a port. Never kills anything."""
    try:
        if IS_WIN:
            out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True).stdout
            for line in out.splitlines():
                if "LISTENING" in line and line.split()[1].endswith(":%d" % port):
                    pid = line.split()[-1]
                    name = subprocess.run(["tasklist", "/FI", "PID eq %s" % pid, "/FO", "CSV", "/NH"],
                                          capture_output=True, text=True).stdout.split(",")[0].strip('"\r\n ')
                    return "pid %s (%s)" % (pid, name or "?")
        else:
            out = subprocess.run(["lsof", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN"], capture_output=True, text=True).stdout
            lines = out.splitlines()[1:]
            if lines:
                f = lines[0].split()
                return "pid %s (%s)" % (f[1], f[0])
    except Exception:
        pass
    return "unknown process"


def lan_ip_for(device):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((device or "192.0.2.1", 8060))  # UDP connect sends nothing
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def find_mitmdump():
    p = shutil.which("mitmdump")
    if p:
        return p
    for cand in (Path(sys.executable).parent / "Scripts" / "mitmdump.exe", Path(sys.executable).parent / "mitmdump"):
        if cand.exists():
            return str(cand)
    return None


def load_state():
    return read_json(STATE, None)


def pid_alive(pid):
    try:
        if IS_WIN:
            out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True, text=True).stdout
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def read_flows():
    rows = []
    if FLOWS.exists():
        for line in FLOWS.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    return rows


# ------------------------------------------------------------------ commands
def cmd_start(a):
    st = load_state()
    if st and pid_alive(st["pid"]):
        die("already running (pid %d, port %d). Run `stop` first." % (st["pid"], st["port"]), 2)
    if port_listening(a.port) or port_listening(a.port, "0.0.0.0"):
        die("port %d is already in use by %s. Not touching it: stop that program or pass --port."
            % (a.port, port_owner(a.port)), 3)
    exe = find_mitmdump()
    if not exe:
        die("mitmdump not found. Install mitmproxy (winget install mitmproxy.mitmproxy, or pip install mitmproxy).", 4)
    HOME.mkdir(parents=True, exist_ok=True)
    allow = sorted({"127.0.0.1", "::1"} | set(a.allow or []) | ({a.device} if a.device else set()))
    if len(allow) <= 2:
        die("pass --device <roku-ip> (or --allow IP): the proxy only serves listed clients.", 2)
    write_json(ALLOW, allow)
    write_json(RULES, [])  # a run always starts with no rules
    FLOWS.write_text("", encoding="utf-8")
    env = dict(os.environ, ROKU_PROXY_HOME=str(HOME), PYTHONUNBUFFERED="1")
    cmd = [exe, "--mode", "reverse:http://127.0.0.1:9", "--listen-host", "0.0.0.0",
           "--listen-port", str(a.port), "--set", "connection_strategy=lazy",
           "--set", "termlog_verbosity=info", "-s", str(ADDON)]
    log = open(LOG, "wb")
    kw = {}
    if IS_WIN:
        kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **kw)
    deadline = time.time() + 75  # cold start is ~15 s on a slow machine
    while time.time() < deadline:
        if proc.poll() is not None:
            tail = LOG.read_text(errors="replace")[-600:]
            die("mitmdump exited during startup:\n" + tail, 4)
        if port_listening(a.port):
            break
        time.sleep(1)
    else:
        proc.kill()
        die("timed out waiting for port %d. See %s" % (a.port, LOG), 4)
    ip = a.lan_ip or lan_ip_for(a.device)
    write_json(STATE, {"pid": proc.pid, "port": a.port, "lan_ip": ip, "started": time.time(), "allow": allow})
    print("listening on %s:%d (pid %d), serving: %s" % (ip, a.port, proc.pid, ", ".join(allow)))
    print("Device Debug Options -> proxy address: %s:%d   form: http://{addr}/;{0}" % (ip, a.port))
    print("state dir: %s" % HOME)


def cmd_stop(a):
    st = load_state()
    if not st:
        print("not running (no state)")
        return
    pid = st["pid"]
    if pid_alive(pid):
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            try:
                os.killpg(os.getpgid(pid), 15)
            except Exception:
                os.kill(pid, 15)
    for _ in range(20):
        if not port_listening(st["port"]):
            break
        time.sleep(0.5)
    write_json(RULES, [])  # never leave a fault rule behind
    try:
        STATE.unlink()
    except OSError:
        pass
    closed = not port_listening(st["port"])
    print("stopped; port %d %s; rules cleared; flows kept at %s" % (st["port"], "closed" if closed else "STILL OPEN", FLOWS))
    if not closed:
        sys.exit(4)


def cmd_status(a):
    st = load_state()
    alive = bool(st and pid_alive(st["pid"]))
    rules = read_json(RULES, [])
    flows = [r for r in read_flows() if "mark" not in r]
    clients = sorted({r.get("client") for r in flows if r.get("client")})
    print(json.dumps({
        "running": alive, "port": st and st["port"], "lan_ip": st and st["lan_ip"], "pid": st and st["pid"],
        "allow": st and st["allow"], "rules": [r.get("id") for r in rules],
        "flows": len(flows), "clients_seen": clients, "state_dir": str(HOME),
    }, indent=2))
    if st and not alive:
        print("note: state says running but the process is gone; run `stop` to clean up", file=sys.stderr)


_MSYS_ROOT = __import__("re").compile(r"^[A-Za-z]:[/\\]Program Files[/\\]Git(/.*)$")


def fix_msys_path(value):
    """Git Bash rewrites an argument like /json into C:/Program Files/Git/json before Python
    sees it. Undo that and say so. (Set MSYS_NO_PATHCONV=1 or use PowerShell to avoid it.)"""
    m = _MSYS_ROOT.match(value.replace("\\", "/"))
    if m:
        print("warning: Git Bash rewrote the path argument; using %r. Set MSYS_NO_PATHCONV=1 to stop this." % m.group(1),
              file=sys.stderr)
        return m.group(1)
    return value


def split_assignment(item):
    """Split PATH=VALUE on the first '=' that is not inside [...] (a selector like [id=X])."""
    depth = 0
    for i, ch in enumerate(item):
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        elif ch == "=" and depth == 0:
            return item[:i], item[i + 1:]
    die("--json-set needs PATH=VALUE, got %r" % item)


def parse_value(raw):
    try:
        return json.loads(raw)
    except Exception:
        return raw


def cmd_rule(a):
    rules = read_json(RULES, [])
    if a.rule_cmd == "list":
        print(json.dumps(rules, indent=2))
        return
    if a.rule_cmd == "clear":
        rules = [r for r in rules if a.id and r.get("id") != a.id]
        write_json(RULES, rules)
        print("cleared %s; %d rule(s) left" % (a.id or "all", len(rules)))
        return
    # add
    if not a.id:
        die("--id is required")
    if a.path_contains:
        a.path_contains = fix_msys_path(a.path_contains)
    match = {k: v for k, v in (("host", a.host), ("op", a.op), ("path_contains", a.path_contains), ("method", a.method), ("body_contains", a.body_contains)) if v}
    if not match:
        die("a rule needs at least one of --host --op --path-contains --method --body-contains")
    rule = {"id": a.id, "match": match}
    if a.times is not None:
        rule["times"] = a.times
    if a.after:
        rule["after"] = a.after
    if a.delay_ms:
        rule["delay_ms"] = a.delay_ms
    if a.drop:
        rule["drop"] = True
    if a.status is not None:
        body = a.body or ""
        headers = {}
        if a.body_file:
            body = Path(a.body_file).read_text(encoding="utf-8")
        if a.body_json:
            body = json.loads(a.body_json)
        rule["respond"] = {"status": a.status, "body": body, "headers": headers}
    rw = {}
    if a.rewrite_status is not None:
        rw["status"] = a.rewrite_status
    if a.json_set:
        rw["json_set"] = []
        for item in a.json_set:
            path, val = split_assignment(item)
            rw["json_set"].append({"path": path, "value": parse_value(val)})
    if a.json_delete:
        rw["json_delete"] = a.json_delete
    if rw:
        rule["rewrite"] = rw
    if "respond" in rule and rw:
        die("use either --status (synthetic answer) or the rewrite options, not both")
    if not any(k in rule for k in ("respond", "rewrite", "delay_ms", "drop")):
        die("a rule needs an action: --status, --rewrite-status, --json-set, --json-delete, --delay-ms or --drop")
    rules = [r for r in rules if r.get("id") != a.id] + [rule]
    write_json(RULES, rules)
    print("rule %s set (%d active)" % (a.id, len(rules)))


def cmd_mark(a):
    HOME.mkdir(parents=True, exist_ok=True)
    with open(FLOWS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"mark": a.label, "ts": round(time.time(), 3)}) + "\n")
    print("mark %s" % a.label)


def cmd_summary(a):
    rows = read_flows()
    since = 0.0
    if a.since_mark:
        marks = [r["ts"] for r in rows if r.get("mark") == a.since_mark]
        if not marks:
            die("no mark named %s" % a.since_mark)
        since = marks[-1]
    elif a.since_seconds:
        since = time.time() - a.since_seconds
    flows = [r for r in rows if "mark" not in r and r.get("ts", 0) >= since]
    if a.host:
        flows = [r for r in flows if a.host.lower() in (r.get("host") or "").lower()]
    if a.op:
        flows = [r for r in flows if r.get("op") == a.op]
    groups = {}
    for r in flows:
        groups.setdefault((r.get("host"), r.get("op") or r.get("path")), []).append(r)
    out = []
    for (host, op), rs in sorted(groups.items(), key=lambda kv: kv[1][0]["ts"]):
        ts = [r["ts"] for r in rs]
        out.append({
            "host": host, "op": op, "count": len(rs),
            "status": {str(s): sum(1 for r in rs if r.get("status") == s) for s in sorted({r.get("status") for r in rs}, key=str)},
            "rules": sorted({r["rule"] for r in rs if r.get("rule")}),
            "at": [time.strftime("%H:%M:%S", time.localtime(t)) for t in ts],
            "gaps_s": [round(b - a_, 1) for a_, b in zip(ts, ts[1:])],
        })
    if a.json:
        print(json.dumps({"total": len(flows), "groups": out, "clients": sorted({r.get("client") for r in flows if r.get("client")})}, indent=2))
        return
    print("%d flows%s" % (len(flows), (" since mark " + a.since_mark) if a.since_mark else ""))
    for g in out:
        print("%s  %s  n=%d  status %s%s" % (g["host"], g["op"], g["count"], g["status"],
              ("  rule " + ",".join(g["rules"])) if g["rules"] else ""))
        if g["count"] > 1 or g["op"] and str(g["op"]).startswith("field:"):
            print("    at %s%s" % (", ".join(g["at"][:12]), ("   gaps(s) " + ", ".join(map(str, g["gaps_s"][:12]))) if g["gaps_s"] else ""))


def cmd_check_device(a):
    deadline = time.time() + a.seconds
    while time.time() < deadline:
        if any(r.get("client") == a.ip and not r.get("blocked") for r in read_flows() if "mark" not in r):
            print("device %s is sending traffic through the proxy" % a.ip)
            return
        time.sleep(1)
    st = load_state() or {}
    print("no traffic from %s in %ds. Check the device's Debug Options proxy address (%s:%s), that it is enabled, "
          "the firewall allows the port, and relaunch the channel." % (a.ip, a.seconds, st.get("lan_ip", "?"), st.get("port", "?")),
          file=sys.stderr)
    sys.exit(2)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--device"); s.add_argument("--port", type=int, default=8888)
    s.add_argument("--allow", action="append"); s.add_argument("--lan-ip")
    s.set_defaults(fn=cmd_start)
    sub.add_parser("stop").set_defaults(fn=cmd_stop)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    r = sub.add_parser("rule"); rs = r.add_subparsers(dest="rule_cmd", required=True)
    ra = rs.add_parser("add")
    ra.add_argument("--id"); ra.add_argument("--host"); ra.add_argument("--op")
    ra.add_argument("--path-contains"); ra.add_argument("--method"); ra.add_argument("--body-contains")
    ra.add_argument("--status", type=int); ra.add_argument("--body"); ra.add_argument("--body-file"); ra.add_argument("--body-json")
    ra.add_argument("--rewrite-status", type=int)
    ra.add_argument("--json-set", action="append"); ra.add_argument("--json-delete", action="append")
    ra.add_argument("--delay-ms", type=int); ra.add_argument("--drop", action="store_true")
    ra.add_argument("--times", type=int); ra.add_argument("--after", type=int)
    rs.add_parser("list")
    rc = rs.add_parser("clear"); rc.add_argument("id", nargs="?")
    r.set_defaults(fn=cmd_rule)
    m = sub.add_parser("mark"); m.add_argument("label"); m.set_defaults(fn=cmd_mark)
    su = sub.add_parser("summary")
    su.add_argument("--since-mark"); su.add_argument("--since-seconds", type=float)
    su.add_argument("--op"); su.add_argument("--host"); su.add_argument("--json", action="store_true")
    su.set_defaults(fn=cmd_summary)
    c = sub.add_parser("check-device"); c.add_argument("ip"); c.add_argument("--seconds", type=int, default=30)
    c.set_defaults(fn=cmd_check_device)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
