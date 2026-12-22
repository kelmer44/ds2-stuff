#!/usr/bin/env python3
"""Check the engine's cursor pictures against an independent decode of the cursors in DARK0001.EXE.
Usage (from re/): .venv/bin/python tools/cursor_check.py   (runs the harness command `cursors`; build the harness first)
A pixel is transparent when its bit in the cursor's AND mask is 1 and its colour is not pure white (white under the mask inverts)."""
import json
import os
import struct
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
EXE = "/Users/gabriel/Desktop/ags/DARKSEED2/DARK0001.EXE"


def resources(d):
    ne = struct.unpack_from("<I", d, 0x3C)[0]
    rt = ne + struct.unpack_from("<H", d, ne + 0x24)[0]
    shift, = struct.unpack_from("<H", d, rt)
    pos, out = rt + 2, {}
    while True:
        tid, count = struct.unpack_from("<HH", d, pos)
        if tid == 0:
            break
        pos += 8
        for _ in range(count):
            off, length, flags, rid = struct.unpack_from("<HHHH", d, pos)
            pos += 12
            names = rt
            out.setdefault(tid, []).append((rid, off << shift, length << shift if False else length << shift))
    return out


def decode(data):
    hotx, hoty = struct.unpack_from("<HH", data, 0)
    hdr, w, h2, planes, bpp = struct.unpack_from("<IiiHH", data, 4)
    h = h2 // 2
    ncolors = struct.unpack_from("<I", data, 4 + 32)[0] or (1 << bpp)
    pal = [tuple(data[4 + 40 + i * 4:4 + 40 + i * 4 + 3][::-1]) for i in range(ncolors)]
    pos = 4 + 40 + ncolors * 4
    pitch = ((w * bpp + 31) // 32) * 4
    xor = [data[pos + y * pitch:pos + (y + 1) * pitch] for y in range(h)]
    pos += pitch * h
    apitch = ((w + 31) // 32) * 4
    andm = [data[pos + y * apitch:pos + (y + 1) * apitch] for y in range(h)]

    def color(row, x):
        if bpp == 8:
            return row[x]
        if bpp == 4:
            return row[x // 2] >> 4 if x % 2 == 0 else row[x // 2] & 15
        return (row[x // 8] >> (7 - x % 8)) & 1
    rows = []
    for y in range(h - 1, -1, -1):          # bottom-up
        s = ""
        for x in range(w):
            bit = andm[y][x // 8] >> (7 - x % 8) & 1
            white = pal[color(xor[y], x)] == (255, 255, 255)
            s += "." if bit and not white else "#"
        rows.append(s)
    return w, h, "/".join(rows) + "/"


def main():
    d = open(EXE, "rb").read()
    res = resources(d)
    groups, cursors = res.get(0x800C, []), {r[0] & 0x7FFF: r for r in res.get(0x8001, [])}
    expected = []
    for rid, off, length in groups:
        hdr = d[off:off + length]
        count, = struct.unpack_from("<H", hdr, 4)
        cid, = struct.unpack_from("<H", hdr, 6 + 12)            # the first picture's resource id
        _, coff, clen = cursors[cid]
        expected.append(decode(d[coff:coff + clen]))
    script = os.path.join(OUT, "cursor_check.txt")
    open(script, "w").write("cursors x\nquit\n")
    subprocess.run([os.path.join(RE, "harness", "run.sh"), script], check=True)
    got = [json.loads(l) for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"cursor"' in l]
    mine = [(g["w"], g["h"], g["rows"]) for g in got if g["cursor"] != "cArrow"]
    print("cursors in the executable %d, in the engine %d (without the built-in arrow)" % (len(expected), len(mine)))
    bad = 0
    for i, e in enumerate(expected):
        match = [g for g in mine if g == e]
        if not match:
            bad += 1
            print("cursor %d (%dx%d): no engine cursor has the same transparent pixels" % (i, e[0], e[1]))
    print("RESULT: %d of %d cursors differ" % (bad, len(expected)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
