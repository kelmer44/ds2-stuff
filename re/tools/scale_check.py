#!/usr/bin/env python3
"""Compare the engine's picture scaling with the original's (1020:0656 run in Unicorn, as emu_scale.py does).

Usage (from re/): .venv/bin/python tools/scale_check.py [--orig-cache FILE]
The same synthetic pictures and scales as emu_scale.py (6 sizes by scales 10 to 180) are scaled by the original and by the
engine (the driver's `scaletest` command, which scales with Sprite::setScale and Sprite::blit), and the new size and every
pixel are compared. Mirrored pictures (the engine flips the picture, the original has a mirror mode) are compared for 12 more cases.
Exit status 0 if everything is equal, except what is listed as known below.
"""
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
import emu_scale

OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
sizes = [(20, 10), (37, 23), (64, 48), (100, 80), (7, 13), (150, 120)]
scales = list(range(10, 181, 3))
# Each case: size, scale, mirrored, and the two placement words (positive ones put the feet outside the picture, the usual ones are negative)
cases = [(sw, sh, sc, 0, 11, 17) for sw, sh in sizes for sc in scales]
cases += [(sw, sh, sc, 1, 11, 17) for sw, sh in ((37, 23), (64, 48)) for sc in (40, 70, 100, 130, 150, 170)]
words = ((-45, -86), (-3, 5), (30, -20))
cases += [(sw, sh, sc, m, a, b) for a, b in words for sw, sh in ((37, 23), (64, 48), (150, 120)) for sc in (10, 40, 70, 100, 130, 150, 180) for m in (0, 1)]

script = ["title"] + ["scaletest %d %d %d %d %d %d" % c for c in cases] + ["quit"]
path = os.path.join(OUT, "scale_check.txt")
with open(path, "w") as f:
    f.write("\n".join(script) + "\n")
if subprocess.run([os.path.join(RE, "harness", "run.sh"), path]).returncode:
    print("INCOMPLETE: the engine run failed")
    sys.exit(2)
engine = [json.loads(l) for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"scaletest"' in l]
if len(engine) != len(cases):
    print("INCOMPLETE: %d results for %d cases" % (len(engine), len(cases)))
    sys.exit(2)

cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
if cache and os.path.exists(cache):
    original = json.load(open(cache))
else:
    orig = emu_scale.Original()
    original = [orig.scale(sw, sh, sc, 2 if m else 0, a, b) for sw, sh, sc, m, a, b in cases]
    if cache:
        json.dump(original, open(cache, "w"))
same = size_differs = pixel_differs = offset_differs = 0
mirror_same = mirror_only_col0 = mirror_differs = mirror_last_column = 0
examples = []
for (sw, sh, sc, mirrored, wa, wb), e, o in zip(cases, engine, original):
    nw, nh, ox, oy, rows = o
    # The feet lie where the picture's top left corner is not: the original scales the placement words (11, 17) too
    if list(e["feet"]) != [-ox, -oy]:
        offset_differs += 1
        if len(examples) < 6:
            examples.append((sw, sh, sc, mirrored, "feet", (-ox, -oy), tuple(e["feet"])))
    if tuple(e["size"]) != (nw, nh):
        size_differs += 1
        examples.append((sw, sh, sc, mirrored, "size", (nw, nh), tuple(e["size"])))
    elif e["rows"] == rows:
        if mirrored:
            mirror_same += 1
        else:
            same += 1
    elif mirrored and [r[1:] for r in e["rows"]] == [r[1:] for r in rows]:
        mirror_only_col0 += 1      # the original's mirror mode writes column 0 last: known, not understood (P042)
    else:
        bad = [(y, x) for y in range(nh) for x in range(nw) if e["rows"][y][x] != rows[y][x]]
        if mirrored and {x for y, x in bad} == {nw - 1}:
            mirror_last_column += 1    # known (P042): the original's mirror mode fills the last column from outside the row
        elif mirrored:
            mirror_differs += 1
        else:
            pixel_differs += 1
        if len(examples) < 6 and not (mirrored and {x for y, x in bad} == {nw - 1}):
            examples.append((sw, sh, sc, mirrored, "pixels", "%d of %d differ, in columns %s of %d" % (
                len(bad), nw * nh, sorted({x for y, x in bad}), nw)))
n_plain = sum(1 for c in cases if not c[3])
print("plain cases %d: equal %d, size differs %d, pixels differ %d" % (n_plain, same, size_differs, pixel_differs))
print("placement offsets: %d of %d cases differ" % (offset_differs, len(cases)))
print("mirrored cases %d: equal %d, equal except column 0 %d, differ only in the last column (known, P042) %d, differ otherwise %d" % (
    len(cases) - n_plain, mirror_same, mirror_only_col0, mirror_last_column, mirror_differs))
for x in examples[:6]:
    print("  ", x)
# Known (P042): a mirrored picture whose only difference is the last column; the original's mirror mode fills it from outside the row
sys.exit(0 if (size_differs == 0 and pixel_differs == 0 and offset_differs == 0 and mirror_differs == 0) else 1)
