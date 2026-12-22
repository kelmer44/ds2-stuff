#!/usr/bin/env python3
"""Compare the player's path search in the engine with the original's (1040:011a run in the headless original), for
start and goal points in room 506 and both values of SysMapBlock (0, and 1 which closes the strip of cells with value 1).

Usage (from re/): .venv/bin/python tools/path_check.py [--orig-cache FILE]
The headless original plays the opening talk and enters room 506 from 505; then the path function is called directly for each
case with the variable set through the game's own setter. The engine does the same through the driver's `path` command.
Exit status 0 if every case gives the same corner cells."""
import json
import os
import struct
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
TOP, HEIGHT = 260, 3          # WALKMAP=RMAP0506 260 3

POINTS = [(375, 300), (365, 292), (290, 283), (330, 284), (365, 285), (300, 330), (450, 310), (362, 295), (295, 297)]
CASES = [(a, b, c, d, v) for (a, b) in POINTS[:3] + POINTS[5:7] for (c, d) in POINTS for v in (0, 1) if (a, b) != (c, d)]
CHOOSE = "0 2 1 0 0 0 1 0 1".split()


def cell(x, y):
    return x // 10 + 8, (y - TOP) // HEIGHT


def to_px(index):
    col, row = index % 80, index // 80
    return col * 10 - 75, row * HEIGHT + HEIGHT // 2 + TOP


def original():
    import contextlib
    import io
    import headless
    args = ["--ticks", "60000", "--click", "40:315:225"]
    for c in CHOOSE:
        args += ["--choose", c]
    args += ["--do", "room:506:505"]
    saved, sys.argv = sys.argv, [sys.argv[0]] + args
    with contextlib.redirect_stdout(io.StringIO()):
        m = headless.main()
    sys.argv = saved
    out = []
    for sx, sy, gx, gy, v in CASES:
        m.call_far(0x1060, 0x0b26, [(v, 2), (0x1b85, 2)])
        m.write(m.dgroup, 0x097c, struct.pack("<h", -1))
        (sc, sr), (gc, gr) = cell(sx, sy), cell(gx, gy)
        m.call_far(0x1040, 0x011a, [(gr, 2), (gc, 2), (sr, 2), (sc, 2), (0, 2)])
        last = struct.unpack("<h", m.read(m.dgroup, 0x097c, 2))[0]
        entries = [struct.unpack("<h", m.read(m.dgroup, 0x3cb2 + 2 * i, 2))[0] for i in range(last + 1)] if last >= 0 else []
        # entry 0 is the goal, the last one the start
        out.append([to_px(e) for e in reversed(entries)])
    return out


def engine():
    script = ["title", "click 315 225"] + ["choose " + c for c in CHOOSE] + ["room 506 505", "wait 1500"]
    script += ["path %d %d %d %d %d" % c for c in CASES] + ["quit"]
    path = os.path.join(OUT, "path_check.txt")
    open(path, "w").write("\n".join(script) + "\n")
    if subprocess.run([os.path.join(RE, "harness", "run.sh"), path]).returncode:
        return None
    rows = [json.loads(l) for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"path"' in l]
    return [[tuple(p) for p in r["points"]] for r in rows]


def main():
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    if cache and os.path.exists(cache):
        a = [[tuple(p) for p in r] for r in json.load(open(cache))]
    else:
        a = original()
        if cache:
            json.dump(a, open(cache, "w"))
    b = engine()
    if b is None or len(b) != len(CASES):
        print("INCOMPLETE: the engine run failed or gave %s results" % (None if b is None else len(b)))
        return 2
    same = differ = 0
    shown = 0
    for case, x, y in zip(CASES, a, b):
        # The original lists the start cell first and the engine does not: compare what follows it
        if x[1:] == y or x == y:
            same += 1
        else:
            differ += 1
            if shown < 8:
                shown += 1
                print("  case %s: original %s, engine %s" % (case, x, y))
    print("path cases %d: same %d, differ %d" % (len(CASES), same, differ))
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
