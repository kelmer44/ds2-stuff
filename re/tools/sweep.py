#!/usr/bin/env python3
"""Enter rooms one at a time on both sides and compare the settled first picture (frames compare, one session per room).

Usage (from re/): .venv/bin/python tools/sweep.py ROOM [ROOM ...]        (summary in analysis/frames/sweep/summary.txt)
One session per room (the opening talk, then `room N F`, see make_sweep.py), because a room that starts a video or a
cut-scene can leave the original busy for good and would block every room after it in one long session.
A room whose run does not finish in 20 minutes is recorded as INCOMPLETE.
"""
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
out = os.path.join(ROOT, "analysis", "frames", "sweep")
os.makedirs(out, exist_ok=True)
summary = open(os.path.join(out, "summary.txt"), "a")
py = os.path.join(RE, ".venv", "bin", "python")
for room in sys.argv[1:]:
    name = "sweep_%s" % room
    subprocess.run([py, os.path.join(RE, "tools", "make_sweep.py"), name, room], check=True)
    folder = os.path.join(out, room)
    os.makedirs(folder, exist_ok=True)
    try:
        r = subprocess.run([py, os.path.join(RE, "tools", "frames_compare.py"), os.path.join(RE, "harness", "sessions", name + ".txt"),
                            "--out", folder], capture_output=True, text=True, timeout=1200)
        text = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        text = "INCOMPLETE: timed out\n"
    open(os.path.join(folder, "result.txt"), "w").write(text)
    # Checkpoint 1 is the room (checkpoint 0 is the opening talk's end, compared by the other sessions)
    lines = text.splitlines()
    pick = []
    on = False
    for l in lines:
        if l.startswith("checkpoint 1"):
            on = True
        elif l.startswith("checkpoint") or l.startswith("RESULT"):
            on = False
        if on or l.startswith("INCOMPLETE"):
            pick.append(l.strip())
    summary.write("room %s: %s\n" % (room, " | ".join(pick) or "no result"))
    summary.flush()
