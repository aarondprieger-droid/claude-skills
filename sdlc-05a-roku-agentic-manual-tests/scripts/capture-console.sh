#!/usr/bin/env bash
# Capture the Roku debug console (port 8085) for a fixed time.
#
# Usage: capture-console.sh <host> <seconds> <outfile>
#
# The Roku allows ONE console connection at a time. Run one capture at a time:
# a second one prints "Console connection is already in use." and this script
# exits 3. A capture that is still running (or an orphan from a killed one)
# holds the slot, so wait for it to end, or stop it, before starting another.
#
# The device replays buffered lines on connect, so a capture can start with
# old output. Filter by timestamp when judging a case. Never pass secrets in
# the arguments; this script needs only the device address.
set -u

host="${1:?usage: capture-console.sh <host> <seconds> <outfile>}"
secs="${2:?usage: capture-console.sh <host> <seconds> <outfile>}"
out="${3:?usage: capture-console.sh <host> <seconds> <outfile>}"

mkdir -p "$(dirname "$out")"

# Open the socket in THIS shell and let timeout kill `cat` directly. Wrapping both
# in `timeout bash -c` kills only the shell and leaves an orphan cat that keeps the
# connection (and the device's single console slot) open.
if ! exec 3<>"/dev/tcp/${host}/8085"; then
  echo "capture failed: cannot reach ${host}:8085" >&2
  exit 4
fi
timeout "$secs" cat <&3 > "$out" 2>&1
status=$?
exec 3<&- 3>&-

# timeout returns 124 when the window elapsed, which is the normal end.
if [ "$status" -ne 0 ] && [ "$status" -ne 124 ]; then
  echo "capture failed (exit $status)" >&2
  exit "$status"
fi

if grep -q "Console connection is already in use" "$out" 2>/dev/null; then
  echo "capture failed: the console already has a connection (another capture or an orphaned cat). Stop it and retry." >&2
  exit 3
fi

lines=$(wc -l < "$out" | tr -d ' ')
echo "captured $lines lines to $out"
if [ "$lines" -eq 0 ]; then
  echo "warning: empty capture, do not judge any case from it" >&2
  exit 2
fi
