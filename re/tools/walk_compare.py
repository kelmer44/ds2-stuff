#!/usr/bin/env python3
"""Compare Mike's walks step by step in the headless original and in the engine.

Usage (from re/): .venv/bin/python tools/walk_compare.py harness/sessions/NAME.txt [--orig-cache FILE]
Both sides record every change of the player's position, facing and walking picture (original: DS:3cae, 3cb0, 8e3c, 156a at
every timer tick; engine: the harness driver's DS2_MIKELOG). The two lists are cut at the first state in the room the session
starts in and compared state by state, so a wrong step length, angle, facing or walking picture shows at the step it starts.
Differences listed in harness/walk_known.txt ("ox,oy,facing,frame ex,ey,facing,frame ROW") are reported but do not fail.
Needs harness/build.sh first. Exit status 0 same, 1 differences. Timing is not compared: only the order of the states.
"""
import contextlib
import io
import json
import os
import re
import struct
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))


def read_session(path):
    return [l.split() for l in open(path) if l.split() and not l.startswith("#")]


def original_states(session, cache=None):
    if cache and os.path.exists(cache):
        return [tuple(s) for s in json.load(open(cache))]
    import headless
    H = headless.Headless
    orig = H.scripted_tick
    seen, last = [], [None]

    def tick(self):
        w = lambda off: struct.unpack("<h", self.read(self.dgroup, off, 2))[0]
        cur = (w(0x3cae), w(0x3cb0), w(0x8e3c), w(0x156a))
        if cur != last[0]:
            last[0] = cur
            seen.append(cur)
        return orig(self)
    H.scripted_tick = tick
    try:
        ticks = "60000" if any(s[0] != "choose" for s in session) else "14000"
        args = ["--ticks", ticks, "--click", "40:315:225"]
        for step in session:
            args += ["--choose", step[1]] if step[0] == "choose" else ["--do", ":".join(step)]
        saved, sys.argv = sys.argv, [sys.argv[0]] + args
        with contextlib.redirect_stdout(io.StringIO()):
            headless.main()
        sys.argv = saved
    finally:
        H.scripted_tick = orig
    if cache:
        json.dump(seen, open(cache, "w"))
    return seen


def engine_states(session):
    import trace_compare
    os.environ["DS2_MIKELOG"] = "1"
    trace_compare.engine(session)
    out = []
    for line in open(os.path.join(OUT, "run", "engine.log"), errors="replace"):
        m = re.match(r"DRIVER mike \d+ (-?\d+) (-?\d+) (-?\d+) (-?\d+)", line)
        if m:
            out.append(tuple(int(g) for g in m.groups()))
    return out


def trim(states):
    """From the first state at the room's entry spot, without repeats."""
    entry = states[0]
    for i, s in enumerate(states):
        if s[3] == 0 and s[:2] != (0, 0) and i > 0:
            entry = i
            break
    out = []
    for s in states[entry:]:
        if not out or out[-1] != s:
            out.append(s)
    return out


def main():
    session = read_session(sys.argv[1])
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    a = trim(original_states(session, cache))
    b = trim(engine_states(session))
    known = {}
    path = os.path.join(RE, "harness", "walk_known.txt")
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith("#"):
                x, y, row = line.split()
                known[(tuple(int(v) for v in x.split(",")), tuple(int(v) for v in y.split(",")))] = row
    new, listed = [], []
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            (listed if (x, y) in known else new).append((i, x, y))
    for i, x, y in new[:15]:
        print("state %d: original %s, engine %s" % (i, x, y))
    for i, x, y in listed:
        print("listed (%s): state %d: original %s, engine %s" % (known[(x, y)], i, x, y))
    print("RESULT: %d states in the original, %d in the engine, %d differences (%d listed)" % (
        len(a), len(b), len(new) + len(listed), len(listed)))
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
