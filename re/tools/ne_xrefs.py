#!/usr/bin/env python3
"""Find who refers to a function through the NE relocation tables (far calls, far pointers, selectors, offsets).

Usage: ne_xrefs.py SEL:OFF [SEL:OFF ...]     (Ghidra selectors, as in ne_segments.py)
A far call (9A off seg) is a selector fix-up with the offset in the code bytes; a selector fix-up that is not part of
a far call (for example a pushed segment value) cannot be matched to an offset and is ignored.
Prints, for every relocation whose target is that address, the segment and offset of the place that holds it.
Internal references name the target segment and offset directly; references through the entry table (segment 0xFF)
are resolved with the entry table. Limits: finds only fixed-up references (calls through relocations); a function
reached by a near call inside its own segment has no relocation, so near callers are searched separately by
scanning the segment for E8 rel16 (reported as 'near call?', a byte pattern, so it can produce false hits).
"""
import struct
import sys

from ne_segments import segments

ATYPE = {0: "low byte", 2: "selector", 3: "far pointer", 5: "offset", 11: "far pointer 32", 13: "offset 32"}


def entry_table(d, ne):
    off, = struct.unpack_from("<H", d, ne + 4)
    ln, = struct.unpack_from("<H", d, ne + 6)
    p, end, ordinal, table = ne + off, ne + off + ln, 1, {}
    while p < end:
        count, seg = d[p], d[p + 1]
        p += 2
        if count == 0:
            break
        for _ in range(count):
            if seg == 0:
                ordinal += 1
                continue
            if seg == 0xFF:
                table[ordinal] = (d[p + 3], struct.unpack_from("<H", d, p + 4)[0])
                p += 6
            else:
                table[ordinal] = (seg, struct.unpack_from("<H", d, p + 1)[0])
                p += 3
            ordinal += 1
    return table


def main():
    d, segs = segments()
    ne = struct.unpack_from("<I", d, 0x3C)[0]
    ent = entry_table(d, ne)
    targets = []
    for a in sys.argv[1:]:
        sel, off = [int(x, 16) for x in a.split(":")]
        targets.append((a, (sel - 0x1000) // 8 + 1, off))
    for s in segs:
        if not s["flags"] & 0x100:
            continue
        end = s["file"] + s["len"]
        count, = struct.unpack_from("<H", d, end)
        for i in range(count):
            at, rt, so = struct.unpack_from("<BBH", d, end + 2 + i * 8)
            a, b = struct.unpack_from("<HH", d, end + 2 + i * 8 + 4)
            if rt & 3 == 0:
                tseg, toff = a & 0xFF, b
            elif rt & 3 == 1:
                tseg, toff = ent.get(b, (None, None))
            else:
                continue
            if at & 0xF == 2 and so >= 3 and d[s["file"] + so - 3] == 0x9A:
                toff = struct.unpack_from("<H", d, s["file"] + so - 2)[0]      # call far ptr: offset is in the code bytes
            elif at & 0xF == 2:
                toff = None
            for name, n, off in targets:
                if tseg == n and toff == off:
                    print("%s referenced from seg %d (sel %04x) offset %04x as %s" % (name, s["n"], s["sel"], so, ATYPE.get(at & 0xF, at)))
    for name, n, off in targets:
        s = [x for x in segs if x["n"] == n][0]
        code = d[s["file"]:s["file"] + s["len"]]
        for p in range(len(code) - 2):
            if code[p] == 0xE8:
                rel, = struct.unpack_from("<h", code, p + 1)
                if (p + 3 + rel) & 0xFFFF == off:
                    print("%s near call? in its own segment at offset %04x" % (name, p))


if __name__ == "__main__":
    main()
