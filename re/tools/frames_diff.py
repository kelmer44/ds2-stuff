#!/usr/bin/env python3
"""The picture half of frames_compare.py (needs Pillow). Argument: a JSON object with pairs, labels, known and out."""
import json
import os
import sys

from PIL import Image, ImageChops, ImageFilter

THRESHOLD = 24
MOVING = 6        # a smaller change between two pictures of the same side already counts as movement
CELL = 8


def read_raw(path):
    """(width, height, 768 palette bytes, palette indices) of a saved frame."""
    d = open(path, "rb").read()
    nl = d.index(b"\n") + 1
    w, h = map(int, d[:nl].split())
    return w, h, d[nl:nl + 768], d[nl + 768:nl + 768 + w * h]


def load(path, palette=None):
    """The frame as a colour picture, with its own palette or the given one."""
    w, h, pal, ix = read_raw(path)
    im = Image.frombytes("P", (w, h), ix)
    im.putpalette(palette or pal)
    return im.convert("RGB")


def palette_mismatch(path_orig, path_eng):
    """How many of the colours the original's picture uses are different in the engine's palette."""
    _, _, po, io = read_raw(path_orig)
    _, _, pe, _ = read_raw(path_eng)
    bad = [i for i in set(io) if max(abs(po[3 * i + c] - pe[3 * i + c]) for c in range(3)) > THRESHOLD]
    return len(bad), len(set(io))


def regions(mask):
    """Group the 8 by 8 cells that hold a difference into 8-connected regions: (count, x0, y0, x1, y1)."""
    w, h = mask.size
    cells = {}
    px = mask.load()
    for y in range(h):
        for x in range(w):
            if px[x, y]:
                key = (x // CELL, y // CELL)
                cells[key] = cells.get(key, 0) + 1
    seen, out = set(), []
    for start in cells:
        if start in seen:
            continue
        stack, group = [start], []
        seen.add(start)
        while stack:
            cx, cy = stack.pop()
            group.append((cx, cy))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (cx + dx, cy + dy)
                    if n in cells and n not in seen:
                        seen.add(n)
                        stack.append(n)
        count = sum(cells[c] for c in group)
        out.append((count, min(c[0] for c in group) * CELL, min(c[1] for c in group) * CELL,
                    max(c[0] for c in group) * CELL + CELL - 1, max(c[1] for c in group) * CELL + CELL - 1))
    return sorted(out, reverse=True)


def known_boxes(path):
    boxes = []
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith("#"):
                f = line.split()
                boxes.append((f[0], tuple(int(v) for v in f[1:5]), f[5]))
    return boxes


def main():
    cfg = json.loads(sys.argv[1])
    boxes = known_boxes(cfg["known"])
    failed = 0
    for i, ((po, pe, po2, pe2), label) in enumerate(zip(cfg["pairs"], cfg["labels"])):
        # The headless original does not model every palette effect, so its colours can be wrong in a whole room while its
        # picture is right. When the palettes differ, its picture is shown with the engine's palette (the same indices
        # then give the same colours) and the palette difference is reported as a region of its own.
        pal_bad, pal_used = palette_mismatch(po, pe)
        epal = read_raw(pe)[2] if pal_bad else None
        a, b = load(po, epal), load(pe)
        mask = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > THRESHOLD else 0)
        regs = regions(mask)

        # What moves between two pictures of a side is animated: its phase is not comparable
        moving = ImageChops.lighter(ImageChops.difference(a, load(po2, epal)).convert("L"), ImageChops.difference(b, load(pe2)).convert("L"))
        moving = moving.point(lambda v: 255 if v > MOVING else 0).filter(ImageFilter.MaxFilter(25))
        mx, my = cfg["mike"][i]

        if pal_bad:
            # A region of its own, with the box -1 -1 -1 -1 in the known file: no pixel region can match it (and it matches no pixel box)
            regs = [(pal_bad, -1, -1, -1, -1)] + regs
        new, old = [], []
        for r in regs:
            hit = next((row for cp, (x0, y0, x1, y1), row in boxes if cp in (label, "*") and r[1] >= x0 and r[2] >= y0 and r[3] <= x1 and r[4] <= y1), None)
            if not hit and not (pal_bad and r[1:] == (-1, -1, -1, -1)):
                area = mask.crop((r[1], r[2], r[3] + 1, r[4] + 1))
                moved = ImageChops.multiply(area, moving.crop((r[1], r[2], r[3] + 1, r[4] + 1)))
                if sum(1 for v in moved.getdata() if v) * 2 >= sum(1 for v in area.getdata() if v):
                    hit = "animated"
            (old if hit else new).append((r, hit))
        print("checkpoint %d (%s): %s" % (i, label, "DIFFERS" if new else "same"))
        for (c, x0, y0, x1, y1), _ in new[:8]:
            if (x0, y0, x1, y1) == (-1, -1, -1, -1):
                print("    palette: %d of the %d colours the original uses differ (compared by palette index)" % (pal_bad, pal_used))
            else:
                print("    %5d px in x %d..%d, y %d..%d" % (c, x0, x1, y0, y1))
        if len(new) > 8:
            print("    ... %d more regions" % (len(new) - 8))
        for (c, x0, y0, x1, y1), row in old:
            if row != "animated":
                if (x0, y0, x1, y1) == (-1, -1, -1, -1):
                    print("    listed (%s): palette, %d of %d colours differ (compared by palette index)" % (row, c, pal_used))
                else:
                    print("    listed (%s): %d px in x %d..%d, y %d..%d" % (row, c, x0, x1, y0, y1))
        animated = [r for r, row in old if row == "animated"]
        if animated:
            print("    animated (a different phase, not compared): %d regions, %d px" % (len(animated), sum(r[0] for r in animated)))
        if regs:
            side = Image.new("RGB", (1920, 480))
            side.paste(a, (0, 0))
            side.paste(b, (640, 0))
            side.paste(mask.convert("RGB"), (1280, 0))
            side.save(os.path.join(cfg["out"], "diff_%d.png" % i))
        failed += bool(new)
    print("RESULT: %d of %d checkpoints differ" % (failed, len(cfg["pairs"])))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
