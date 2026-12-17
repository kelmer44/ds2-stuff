#!/bin/sh
# The gate before a commit: run every session through the state compare and the channels compare.
# Usage: re/harness/check.sh [session ...]   (default: opening room101 kitchen). Takes about ten minutes: the original is slow.
# Build the engine first with re/harness/build.sh. Exit status 0 only if no unlisted difference.
RE=$(cd "$(dirname "$0")/.." && pwd)
cd "$RE" || exit 2
SESSIONS=${*:-opening room101 kitchen}
status=0
for s in $SESSIONS; do
	echo "=== $s: state"
	out=$(.venv/bin/python tools/trace_compare.py harness/sessions/$s.txt 2>&1) || status=1
	echo "$out" | grep -E "^checkpoint|RESULT|INCOMPLETE|^    [a-z_]+ +original"
	echo "=== $s: channels"
	out=$(.venv/bin/python tools/channels.py harness/sessions/$s.txt 2>&1) || status=1
	echo "$out" | tail -25
done
exit $status
