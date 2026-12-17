#!/bin/sh
# Build a headless, scriptable ScummVM with the current darkseed2 engine, without touching the engine worktree.
# The build tree is a copy of the ScummVM sources with engines/darkseed2 linked to the worktree and the null
# platform layer replaced by re/harness/driver.cpp. Usage: re/harness/build.sh
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SRC=${SCUMMVM_SRC:-$ROOT/../scummvm-darkseed2}
OUT=${DS2_HARNESS_OUT:-$ROOT/analysis/engine-harness}
mkdir -p "$OUT/src" "$OUT/build"
git -C "$SRC" ls-files -z | grep -zv '^engines/darkseed2/' | rsync -a --files-from=- --from0 "$SRC/" "$OUT/src/"
[ -e "$OUT/src/engines/darkseed2" ] || ln -s "$(cd "$SRC" && pwd)/engines/darkseed2" "$OUT/src/engines/darkseed2"
cmp -s "$ROOT/re/harness/driver.cpp" "$OUT/src/backends/platform/null/null.cpp" ||
	cp "$ROOT/re/harness/driver.cpp" "$OUT/src/backends/platform/null/null.cpp"
cd "$OUT/build"
[ -f config.mk ] || ../src/configure --backend=null --disable-all-engines --enable-engine=darkseed2 --disable-discord --disable-sparkle --disable-cloud
make -j12
