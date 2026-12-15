#!/usr/bin/env python3
"""Run the game's own GFILE.HDR loader (1028:09f6) in Unicorn, with Win16 file and memory services
modelled (win16_stubs.py), and compare the tables it builds with the real GFILE.HDR bytes.

Run from re/tools with re/.venv/bin/python.
"""
import struct
import sys

import glue_verify
import win16_stubs
from ne_unicorn import Machine

DATA_SEL = 0x10E0   # far data segment that holds the tables (segment 29)


def run():
    m = Machine()
    win16_stubs.install(m)
    m.call_far(0x1028, 0x09F6, [])
    return m


def check(m):
    hdr = open(win16_stubs.GAME + "GFILE.HDR", "rb").read()
    n, k = struct.unpack_from("<HH", hdr, 0)
    problems = []
    got_n, got_k = struct.unpack("<HH", m.read(DATA_SEL, 0x275E, 2) + m.read(DATA_SEL, 0x2760, 2))
    if (got_n, got_k) != (n, k):
        problems.append("counts: real routine %d/%d, file %d/%d" % (got_n, got_k, n, k))
    # glue names: 32 bytes each at 0x29e8
    for i in range(n):
        want = hdr[4 + 64 * i:4 + 64 * i + 32]
        got = m.read(DATA_SEL, 0x29E8 + 0x20 * i, 32)
        if got != want:
            problems.append("glue name %d differs" % i)
            break
    # entry table: far pointer at 0x2764 (offset) / 0x2766 (selector), n*22 bytes after the glue table
    off, sel = struct.unpack("<HH", m.read(DATA_SEL, 0x2764, 4))
    want = hdr[4 + 64 * n:4 + 64 * n + 22 * k]
    got = bytearray()
    pos = 0
    while pos < len(want):
        take = min(len(want) - pos, 0x10000 - ((off + pos) & 0xFFFF))
        got += m.read(sel + 8 * ((off + pos) >> 16), (off + pos) & 0xFFFF, take)
        pos += take
    if bytes(got) != want:
        problems.append("entry table differs (%d bytes)" % len(want))
    return n, k, problems


def mutants():
    """Deliberately wrong stand-ins: the check must notice each one."""
    import struct as st

    def broken(kind):
        m = Machine()
        win16_stubs.install(m)
        orig_read = m.import_handlers["_HREAD"]
        orig_seek = m.import_handlers["_LLSEEK"]
        if kind == "short read":
            m.import_handlers["_HREAD"] = (lambda m, hd, ptr, n: orig_read[0](m, hd, ptr, max(n - 1, 0)), orig_read[1])
        elif kind == "seek ignores origin":
            m.import_handlers["_LLSEEK"] = (lambda m, hd, off, org: orig_seek[0](m, hd, off, 0), orig_seek[1])
        elif kind == "read lands one byte late":
            m.import_handlers["_HREAD"] = (lambda m, hd, ptr, n: orig_read[0](m, hd, (ptr[0], ptr[1] + 1), n), orig_read[1])
        elif kind == "huge block without selector step":
            m.import_handlers["GLOBALLOCK"] = (lambda m, hd: (hd, 0), m.import_handlers["GLOBALLOCK"][1])
            orig_alloc = m.import_handlers["GLOBALALLOC"]
            m.import_handlers["GLOBALALLOC"] = (lambda m, f, size: m.global_alloc(min(size, 0x10000)), orig_alloc[1])
        try:
            m.call_far(0x1028, 0x09F6, [])
            return check(m)[2]
        except Exception as e:
            return ["raised %s" % type(e).__name__]

    for kind in ("short read", "seek ignores origin", "read lands one byte late", "huge block without selector step"):
        print("wrong stand-in %-34s %s" % (kind, "caught" if broken(kind) else "NOT CAUGHT"))


if __name__ == "__main__":
    if "--mutants" in sys.argv:
        mutants()
        sys.exit(0)
    m = run()
    n, k, problems = check(m)
    print("glue files %d, entries %d; DOS calls made: %s" % (n, k, sorted(set(m.dos.log))))
    print("PROBLEMS: %s" % problems if problems else "tables built by the original routine match GFILE.HDR")
    sys.exit(1 if problems else 0)
