#!/usr/bin/env bash
# Fail if the probe marker is present in a source tree or a zip package.
#
# Usage: probe-scan.sh <path> [<path> ...]
#   <path> is a directory (scanned recursively) or a .zip (listed and searched).
# Marker defaults to AGENT_PROBE; override with PROBE_MARKER.
# Prints "clean" and exits 0 when nothing is found, otherwise lists hits and exits 1.
set -u

marker="${PROBE_MARKER:-AGENT_PROBE}"
[ "$#" -ge 1 ] || { echo "usage: probe-scan.sh <path> [<path> ...]" >&2; exit 64; }

found=0
for target in "$@"; do
  if [ -d "$target" ]; then
    # Skip generated output and VCS data; the real tree must be free of the marker.
    hits=$(grep -rIl --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=out \
           -- "$marker" "$target" 2>/dev/null || true)
  elif [ -f "$target" ]; then
    tmp=$(mktemp -d)
    if command -v unzip >/dev/null 2>&1 && unzip -q -o "$target" -d "$tmp" 2>/dev/null; then
      hits=$(grep -rIl -- "$marker" "$tmp" 2>/dev/null || true)
    else
      echo "cannot unpack $target, treat as not verified" >&2
      rm -rf "$tmp"
      found=1
      continue
    fi
    rm -rf "$tmp"
  else
    echo "not found: $target" >&2
    found=1
    continue
  fi

  if [ -n "$hits" ]; then
    echo "marker '$marker' found in $target:"
    echo "$hits"
    found=1
  fi
done

if [ "$found" -eq 0 ]; then
  echo "clean"
fi
exit "$found"
