#!/bin/sh
# Run a harness script in the engine. Usage: re/harness/run.sh SCRIPT [virtual-seconds-limit]
# State dumps go to analysis/engine-harness/run/state.jsonl, the engine's log to engine.log beside it.
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
R=${DS2_HARNESS_OUT:-$ROOT/analysis/engine-harness}
GAME=${DS2_GAME:-/Users/gabriel/Desktop/ags/DARKSEED2}
mkdir -p "$R/run/saves"
: > "$R/run/scummvm.ini"
rm -f "$R/run/state.jsonl"
DS2_SCRIPT=$1 DS2_OUT=$R/run/state.jsonl DS2_LIMIT=${2:-1200} timeout 300 "$R/build/scummvm" \
	-c "$R/run/scummvm.ini" --savepath="$R/run/saves" --random-seed=1 --subtitles --path="$GAME" \
	--extrapath="${DS2_ENGINE_DATA:-/Users/gabriel/Desktop/source/scummvm-darkseed2/dists/engine-data}" \
	${DS2_ARGS} darkseed2 > "$R/run/engine.log" 2>&1
