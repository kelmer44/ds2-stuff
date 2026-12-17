#!/usr/bin/env python3
"""Image scaling: the original routine 1020:0656 (with the stretch code 10c0:0000 / 10c8:* it calls) run in Unicorn on
synthetic 8-bit pictures, compared with (a) nearest-pixel models and (b) a transcription of the engine's sampling
(Sprite::blit with _scaleInverse, sprite.cpp) and size rule (Sprite::getWidth/getHeight).

Not engine code. Run from re/tools with re/.venv/bin/python:  emu_scale.py [--probe]
"""
import struct
import sys

import win16_stubs
from ne_unicorn import Machine

SRC_REC = 0x8000      # near source image record in the data segment
DST_REC = 0x8100      # destination image record
HDR = 14 + 40 + 1024  # file header + info header + 256-entry palette


def stride(w):
    return (w + 3) & ~3


def make_bmp(w, h, skip=0, length=None):
    """The game's picture format: file header, info header, palette, then for every row (storage order) a word with the
    count of transparent pixels on the left, a word with the number of stored pixels, and those pixels (no row padding).
    Pixel (x, r) of storage row r holds 1 + (x + 7 * r) % 250."""
    length = w - skip if length is None else length
    body = bytearray()
    for r in range(h):
        body += struct.pack("<HH", skip, length)
        body += bytes(1 + (x + 7 * r) % 250 for x in range(skip, skip + length))
    data = bytearray(HDR) + body
    data[0:2] = b"BM"
    struct.pack_into("<IHHI", data, 2, len(data), 0, 0, HDR)
    struct.pack_into("<IiiHHIIiiII", data, 14, 40, w, h, 1, 8, 0, len(body), 0, 0, 256, 0)
    for i in range(256):
        data[54 + 4 * i:58 + 4 * i] = bytes((i, i, i, 0))
    return bytes(data)


class Original:
    def __init__(self):
        self.m = Machine()
        win16_stubs.install(self.m)

    def scale(self, w, h, scale128, mode, offx=0, offy=0, skip=0, length=None):
        m = self.m
        if hasattr(m, "_heap_next"):                            # the harness heap never frees: start over for every case
            m._heap_next, m._sel_next = m.HEAP_LIN, 0x1100
        bmp = make_bmp(w, h, skip, length)
        sel = m.global_alloc(len(bmp))
        m.write(sel, 0, bmp)
        m.write(m.dgroup, SRC_REC, bytes(32))
        m.write(m.dgroup, SRC_REC + 2, struct.pack("<HH", 0, sel))
        m.write(m.dgroup, SRC_REC + 8, struct.pack("<hhhh", w, h, offx, offy))
        m.write(m.dgroup, DST_REC, bytes(32))
        m.call_far(0x1020, 0x0656, [(mode, 2), (scale128, 2), (m.dgroup, 2), (DST_REC, 2), (m.dgroup, 2), (SRC_REC, 2), (0, 2)],
                   regs=dict(eax=0, ebx=0, ecx=0, edx=0, esi=0, edi=0, ebp=0))
        off, dsel = struct.unpack("<HH", m.read(m.dgroup, DST_REC + 2, 4))
        nw, nh, ox, oy = struct.unpack("<hhhh", m.read(m.dgroup, DST_REC + 8, 8))
        block = m.read(dsel, off, HDR + stride(nw) * nh)
        rows = []
        for y in range(nh):                      # storage order
            r = HDR + y * stride(nw)
            rows.append(list(block[r:r + nw]))
        return nw, nh, ox, oy, rows


def probe():
    o = Original()
    nw, nh, ox, oy, rows = o.scale(20, 10, 64, 0, 4, 6)
    print("size", nw, nh, "offsets", ox, oy)
    for r in rows[:5]:
        print(r)


def debug():
    o = Original()
    m = o.m
    w, h = 20, 10
    bmp = make_bmp(w, h)
    sel = m.global_alloc(len(bmp))
    m.write(sel, 0, bmp)
    m.write(m.dgroup, SRC_REC, bytes(32))
    m.write(m.dgroup, SRC_REC + 2, struct.pack("<HH", 0, sel))
    m.write(m.dgroup, SRC_REC + 8, struct.pack("<hhhh", w, h, 0, 0))
    m.write(m.dgroup, DST_REC, bytes(32))
    m.call_far(0x1020, 0x0656, [(0, 2), (64, 2), (m.dgroup, 2), (DST_REC, 2), (m.dgroup, 2), (SRC_REC, 2), (0, 2)])
    off, dsel = struct.unpack("<HH", m.read(m.dgroup, DST_REC + 2, 4))
    print("dst block", hex(off), hex(dsel))
    blk = m.read(dsel, off, HDR + 64)
    print(blk[:60].hex())
    print(blk[HDR:HDR + 32].hex())
    print(m.read(dsel, off, 14)[:14].hex(), "rec", m.read(m.dgroup, DST_REC, 32).hex())


def trace():
    from unicorn import UC_HOOK_CODE
    o = Original()
    m = o.m
    seen = []

    def cb(uc, addr, size, user):
        seen.append(addr)
    lo = 0x400000 + 25 * 0x20000
    m.uc.hook_add(UC_HOOK_CODE, cb, None, lo, lo + 0x20000)
    r = o.scale(20, 10, 64, 0)
    off, dsel = struct.unpack("<HH", o.m.read(o.m.dgroup, DST_REC + 2, 4))
    blk = o.m.read(dsel, off, 0x2000)
    nz = [i for i, b in enumerate(blk) if b and i >= 54]
    print("nonzero bytes after the 54-byte headers:", len(nz), "first offsets", nz[:8], "last", nz[-3:])
    print("instructions executed in segment 10c8:", len(seen), "first", [hex(a - lo) for a in seen[:5]], "last", [hex(a - lo) for a in seen[-3:]])
    print("distinct addresses", len(set(seen)))


def writes():
    from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
    from unicorn import x86_const as x
    o = Original()
    m = o.m
    lo = 0x400000 + 25 * 0x20000
    log = []
    cur = {}

    def code(uc, addr, size, user):
        cur["pc"] = addr - lo

    def wr(uc, access, addr, size, value, user):
        if 0 <= cur.get("pc", -1) < 0x20000:
            log.append((cur["pc"], addr, size, value))
    m.uc.hook_add(UC_HOOK_CODE, code, None, lo, lo + 0x20000)
    m.uc.hook_add(UC_HOOK_MEM_WRITE, wr)
    o.scale(20, 10, 64, 0)
    print("writes from segment 10c8:", len(log))
    seen = {}
    for pc, addr, size, value in log:
        seen.setdefault(pc, []).append((hex(addr), size, value))
    for pc, v in list(seen.items())[:12]:
        print(hex(pc), len(v), v[:3])
    other = [(pc, a, sz, val) for pc, a, sz, val in log if not (0x7a0000 <= a < 0x7b0000)]
    print("writes outside the stack:", len(other), "pcs", sorted(set(hex(x[0]) for x in other))[:10], "addr range", hex(min(x[1] for x in other)) if other else None, hex(max(x[1] for x in other)) if other else None)
    print("sample", [(hex(a), sz, val) for pc, a, sz, val in other[:6]])
    from ne_unicorn import SEG_LIN0
    print("dst linear base?", hex(m.uc.reg_read(0)) if False else "")


def args():
    from unicorn import UC_HOOK_CODE
    from unicorn import x86_const as x
    o = Original()
    m = o.m
    entry = 0x400000 + 24 * 0x20000

    def code(uc, addr, size, user):
        esp = uc.reg_read(x.UC_X86_REG_ESP)
        words = struct.unpack("<" + "H" * 24, m.read(m.dgroup, esp & 0xFFFF, 48))
        print("10c0:0000 entered, stack words (return ip, cs, then arguments):", [hex(w) for w in words])
    m.uc.hook_add(UC_HOOK_CODE, code, None, entry, entry)
    o.scale(20, 10, 64, 0)


VARIANT = None


def ratio32(a, b):
    """10c8:0073: ratio a/b as integer part and 32-bit fraction (equal sizes: exactly 1)."""
    if a == b:
        return 1 << 32
    if a < b:
        return (a << 32) // b
    return ((a // b) << 32) | (((a % b) << 32) // b)


def library_rows(sw, sh, dh):
    """From the code of the stretch library (10c8:0223 enlarging rows, 10c8:039e shrinking rows, no clipping):
    columns: destination j takes source floor(j * ratio32(sw, dw) / 2^32).
    rows, enlarging (sh < dh): error starts at dh - 1; after each destination row error -= sh; on a borrow error += dh and
    the next source row is taken. Rows, shrinking (sh >= dh): error starts at sh - 1; after each destination row source rows
    are advanced while error -= dh stays non-negative, then error += sh (so at least one source row is passed)."""
    srcrow = []
    r, err = 0, (dh - 1 if sh < dh else sh - 1)
    for _ in range(dh):
        srcrow.append(r)
        if VARIANT == "rows exact":
            r = (len(srcrow) * sh) // dh
            continue
        if sh < dh:
            err -= sh
            if err < 0:
                err += dh
                r += 1
        else:
            while True:
                r += 1
                err -= dh
                if err < 0:
                    break
            err += sh
    return srcrow




def library_cols(sw, dw):
    rx = ratio32(sw, dw)
    if VARIANT == "8-bit ratio":
        rx = (rx >> 24) << 24
    return [(x * rx) >> 32 for x in range(dw)]


def model_library(sw, sh, dw, dh, mirrored=False):
    cols = library_cols(sw, dw)
    if mirrored:                      # written from the right end backwards: destination dw-1-j takes what j takes in the plain copy
        cols = cols[::-1]
    rows = library_rows(sw, sh, dh)
    return [[src_pixel(cols[x], rows[y]) for x in range(dw)] for y in range(dh)]


def model_exact(sw, sh, dw, dh):
    """Nearest pixel: destination j takes source floor(j * src / dst) (exact rational)."""
    return [[src_pixel(x * sw // dw, y * sh // dh) for x in range(dw)] for y in range(dh)]


def model_ratio32(sw, sh, dw, dh):
    """Same, with the ratio held as a 32-bit fraction (truncated), the way the library keeps it."""
    rx = (sw << 32) // dw
    ry = (sh << 32) // dh
    return [[src_pixel((x * rx) >> 32, (y * ry) >> 32) for x in range(dw)] for y in range(dh)]


def model_engine(sw, sh, scale128):
    """Sprite::getWidth/getHeight and Sprite::blit (sprite.cpp): the scale is a 16.16 number, the stepping uses its inverse
    (doubleToFrac(1 / fracToDouble(scale)), truncated); destination j takes source floor(j * inverse / 65536)."""
    scale = scale128 * 512
    dw, dh = sw * scale // 65536, sh * scale // 65536
    inv = int((1.0 / (scale / 65536.0)) * 65536)
    return dw, dh, [[src_pixel(x * inv // 65536, y * inv // 65536) for x in range(dw)] for y in range(dh)]


def src_pixel(x, y):
    return 1 + (x + 7 * y) % 250


def run(quick=False):
    import collections
    o = Original()
    sizes = [(20, 10), (37, 23), (64, 48), (100, 80), (7, 13), (150, 120)]
    scales = list(range(10, 181, 7 if quick else 3))
    c = collections.Counter()
    bad = collections.defaultdict(list)
    for sw, sh in sizes:
        for sc in scales:
            nw, nh, ox, oy, rows = o.scale(sw, sh, sc, 0, 11, 17)
            c["cases"] += 1
            ew = max(5, sw * sc // 128) if sh * sc // 128 >= 5 and sw * sc // 128 >= 5 else 5
            eh = max(5, sh * sc // 128) if sw * sc // 128 >= 5 and sh * sc // 128 >= 5 else 5
            if (nw, nh) != (ew, eh):
                c["size differs from contract"] += 1
            if (ox, oy) != (11 * sc // 128, 17 * sc // 128):
                c["offset differs from contract"] += 1
            for name, model in (("exact", model_exact(sw, sh, nw, nh)), ("library model", model_library(sw, sh, nw, nh))):
                if model == rows:
                    c["original = " + name] += 1
            if sc in (40, 100, 150) and (sw, sh) in ((37, 23), (64, 48)):
                m = {k: o.scale(sw, sh, sc, k, 11, 17) for k in (1, 2, 3)}
                c["mirror cases"] += 1
                c["mode 1 = mode 0"] += m[1][2:] == (ox, oy, rows)
                mm = model_library(sw, sh, nw, nh, True)
                c["mode 2 = library model, written from the right"] += m[2][4] == mm and m[2][:2] == (nw, nh)
                c["mode 2 = same except the pixel written last (column 0)"] += [r[1:] for r in m[2][4]] == [r[1:] for r in mm]
                c["mode 2 offset x = -((w + offx) * scale / 128)"] += m[2][2] == -((sw + 11) * sc // 128) and m[2][3] == oy
                c["mode 3 = mode 2"] += m[3] == m[2]
            gw, gh, grid = model_engine(sw, sh, sc)
            if (gw, gh) != (nw, nh):
                c["engine size differs"] += 1
                if len(bad["engine size"]) < 4:
                    bad["engine size"].append((sw, sh, sc, (nw, nh), (gw, gh)))
            elif grid == rows:
                c["engine pixels = original"] += 1
            else:
                diff = sum(1 for y in range(nh) for x in range(nw) if grid[y][x] != rows[y][x])
                c["engine pixels differ"] += 1
                if len(bad["engine pixels"]) < 6:
                    bad["engine pixels"].append((sw, sh, sc, (nw, nh), "%d of %d pixels" % (diff, nw * nh)))
    return c, bad


if __name__ == "__main__":
    if "--probe" in sys.argv:
        probe()
    elif "--debug" in sys.argv:
        debug()
    elif "--trace" in sys.argv:
        trace()
    elif "--writes" in sys.argv:
        writes()
    elif "--args" in sys.argv:
        args()
    else:
        if "--mutants" in sys.argv:
            for v in ("8-bit ratio", "rows exact"):
                VARIANT = v
                c, _ = run(True)
                print("wrong library model %-14s %s" % (v, "caught (matches the original in %d of %d cases)" % (c["original = library model"], c["cases"]) if c["original = library model"] < c["cases"] else "NOT CAUGHT"))
            sys.exit(0)
        c, bad = run("--quick" in sys.argv)
        for k, v in sorted(c.items()):
            print("%-34s %d" % (k, v))
        for k, v in bad.items():
            print(k)
            for e in v:
                print("   ", e)
