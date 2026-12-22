#!/usr/bin/env python3
"""Enter every room in the engine alone and fail on any problem the engine reports. Needs no original.

Usage (from re/): .venv/bin/python tools/rooms_load.py [ROOM ...]      (default: every room that has a file)
The session is the opening talk, then `room N F` for each room (F: a room its entry lines name, harness/room_froms.json) and a
state dump. The engine's log is read with the game-flow messages on: a room fails if the engine warns while loading it
(lines matching nothing in harness/rooms_known.txt, one regular expression per line) or if the state dump after it names
another room. A room that does not parse (for example the entry section after the sprite section, P078) shows up as a warning.
Exit status 0 if every room loaded cleanly, 1 otherwise, 2 if the engine run itself failed.
"""
import json
import os
import re
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))

froms = json.load(open(os.path.join(RE, "harness", "room_froms.json")))
rooms = [int(r) for r in sys.argv[1:]] or sorted(int(r) for r in froms if int(r) not in (1, 2, 101))
known = [re.compile(l.strip()) for l in open(os.path.join(RE, "harness", "rooms_known.txt"))
         if l.strip() and not l.startswith("#")]

talk = [l.strip() for l in open(os.path.join(RE, "harness", "sessions", "room101.txt")) if l.startswith("choose")]
script = ["title", "click 315 225"] + talk + ["idle", "still"]
for r in rooms:
    pred = next((x for x in froms[str(r)] if x), 0)
    script += ["room %d %d" % (r, pred), "wait 1500", "dump r%d" % r]
script.append("quit")
path = os.path.join(OUT, "rooms_load.txt")
with open(path, "w") as f:
    f.write("\n".join(script) + "\n")

env = dict(os.environ, DS2_ARGS="--debugflags=Gameflow -d1", DS2_LIMIT=str(3000 + 150 * len(rooms)))
status = subprocess.run([os.path.join(RE, "harness", "run.sh"), path], env=env).returncode
if status:
    print("INCOMPLETE: the engine run ended with status %d" % status)
    sys.exit(2)

problems = []
room = "the start"
for line in open(os.path.join(OUT, "run", "engine.log"), errors="replace"):
    line = line.rstrip("\n")
    m = re.match(r"Room transition \S*->(\d+)", line)
    if m:
        room = m.group(1)
    elif line.startswith("WARNING:") or line.startswith("ERROR:"):
        if not any(k.search(line) for k in known):
            problems.append("room %s: %s" % (room, line))

reached = {}
for l in open(os.path.join(OUT, "run", "state.jsonl")):
    d = json.loads(l)
    reached[d.get("label")] = d.get("room")
for r in rooms:
    if reached.get("r%d" % r) != "%04d" % r:
        problems.append("room %d: not reached (the engine was in room %s)" % (r, reached.get("r%d" % r)))

for p in problems:
    print(p)
print("RESULT: %d rooms entered, %d problems" % (len(rooms), len(problems)))
sys.exit(1 if problems else 0)
