#!/usr/bin/env python3
"""Write a frames-compare session that enters rooms in turn: the opening talk, then `room N F` for each room.

Usage (from re/): .venv/bin/python tools/make_sweep.py NAME ROOM [ROOM ...]   -> harness/sessions/NAME.txt
F is the first room another room's `From=` lines name for it (harness/room_froms.json, read from the game's room files with
the driver's `res` command): the game sets FromRoom to it when Mike walks through the matching door. Run the session with
tools/frames_compare.py. Both sides jump straight into the room, so what the opening talk left (variables, items) is the same on both.
"""
import json
import os
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
froms = json.load(open(os.path.join(RE, "harness", "room_froms.json")))
name, rooms = sys.argv[1], [int(r) for r in sys.argv[2:]]
talk = [l for l in open(os.path.join(RE, "harness", "sessions", "room101.txt")) if l.startswith("choose")]
with open(os.path.join(RE, "harness", "sessions", name + ".txt"), "w") as f:
    f.write("# Room sweep: the opening talk, then each room entered from a room its entry lines name\n")
    f.writelines(talk)
    for r in rooms:
        pred = next((x for x in froms[str(r)] if x), 0)
        f.write("room %d %d\n" % (r, pred))
