#!/bin/sh
# The gate before a commit: load every room in the engine (no original needed), then run every session through the state compare, the walk compare, the frames compare and the channels compare.
# Usage: re/harness/check.sh [session ...]   (default: opening room101 kitchen chair).
# What the original does is saved in analysis/orig-cache/ and read from there on the next run (the original is slow and does not change
# with the engine). The saved files are named by a hash of the session and of the tools that run the original, so changing any of those
# starts a new set by itself. DS2_FRESH=1 runs the original again. The first run takes about twenty minutes, a run with saved results much less.
# Build the engine first with re/harness/build.sh. Exit status 0 only if no unlisted difference.
RE=$(cd "$(dirname "$0")/.." && pwd)
cd "$RE" || exit 2
SESSIONS=${*:-opening room101 kitchen chair}
CACHE=$RE/../analysis/orig-cache
mkdir -p "$CACHE"
# The tools that decide what each kind of saved original result holds: the emulator, plus the compare tool that records it
CORE="tools/headless.py tools/ne_unicorn.py tools/win16_stubs.py"
stamp() { cat "$@" | shasum | cut -c1-10; }
if [ -n "$DS2_FRESH" ]; then FRESH=-$$; else FRESH=; fi
status=0
echo "=== rooms: load every room in the engine"
out=$(.venv/bin/python tools/rooms_load.py 2>&1) || status=1
echo "$out" | tail -15
echo "=== scaling: engine against the original's scaler"
out=$(.venv/bin/python tools/scale_check.py --orig-cache "$CACHE/scale-$(stamp tools/emu_scale.py tools/ne_unicorn.py tools/win16_stubs.py tools/scale_check.py)$FRESH.json" 2>&1) || status=1
echo "$out" | tail -6
echo "=== paths: the player's path search against the original, with SysMapBlock 0 and 1"
out=$(.venv/bin/python tools/path_check.py --orig-cache "$CACHE/path-$(stamp $CORE tools/path_check.py)$FRESH.json" 2>&1) || status=1
echo "$out" | tail -9
echo "=== variables: conditions and changes against the original's term code"
out=$(.venv/bin/python tools/var_check.py --orig-cache "$CACHE/var-$(stamp $CORE tools/emu_variables.py tools/var_check.py)$FRESH.json" 2>&1) || status=1
echo "$out" | tail -8
echo "=== conversations: which entries are offered, against the original's dialog"
out=$(.venv/bin/python tools/conv_check.py --orig-cache "$CACHE/conv-$(stamp $CORE tools/emu_conv.py tools/conv_check.py)$FRESH.json" 2>&1) || status=1
echo "$out" | tail -8
echo "=== animations: how room animations cycle, against the original"
out=$(.venv/bin/python tools/anim_compare.py --orig-cache "$CACHE/anim-$(stamp $CORE tools/anim_compare.py)$FRESH" 2>&1) || status=1
echo "$out" | tail -9
for s in $SESSIONS; do
	sess=harness/sessions/$s.txt
	echo "=== $s: state"
	out=$(.venv/bin/python tools/trace_compare.py harness/sessions/$s.txt --orig-cache "$CACHE/$s-$(stamp $sess $CORE tools/trace_compare.py)$FRESH.state.json" 2>&1) || status=1
	echo "$out" | grep -E "^checkpoint|RESULT|INCOMPLETE|^    [a-z_]+ +original"
	echo "=== $s: walk"
	out=$(.venv/bin/python tools/walk_compare.py harness/sessions/$s.txt --orig-cache "$CACHE/$s-$(stamp $sess $CORE tools/walk_compare.py)$FRESH.walk.json" 2>&1) || status=1
	echo "$out" | tail -8
	echo "=== $s: frames"
	c=$CACHE/$s-$(stamp $sess $CORE tools/frames_compare.py tools/film_orig.py)$FRESH.frames
	mkdir -p "$c"
	out=$(.venv/bin/python tools/frames_compare.py harness/sessions/$s.txt --out ../analysis/frames/$s --orig-cache "$c" 2>&1) || status=1
	echo "$out" | tail -12
	echo "=== $s: channels"
	out=$(.venv/bin/python tools/channels.py harness/sessions/$s.txt --orig-cache "$CACHE/$s-$(stamp $sess $CORE tools/channels.py tools/channels_orig.py)$FRESH.channels.json" 2>&1) || status=1
	echo "$out" | tail -25
done
exit $status
