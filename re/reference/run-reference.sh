#!/bin/bash
# Start the Dark Seed II reference runtime: DOSBox-X + Windows 3.11 on a working copy of the game.
# The original install under DS2/ is never touched; the copy lives in local-media/reference/.
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
RUN="$ROOT/local-media/reference"
mkdir -p "$ROOT/re/captures"
cd "$RUN"
exec /Applications/dosbox-x.app/Contents/MacOS/dosbox-x -nopromptfolder -defaultdir "$RUN" -conf "$ROOT/re/reference/dosbox-ref.conf" "$@"
