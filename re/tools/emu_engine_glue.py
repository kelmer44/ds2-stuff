#!/usr/bin/env python3
"""The engine's own glue decompression code (copied verbatim into re/port_tests/engine_glue.c, built with
ASan and UBSan) against the original routine run in Unicorn, over every compressed glue file.

Build first:  clang -O1 -g -fsanitize=address,undefined -o <scratch>/engine_glue re/port_tests/engine_glue.c
Usage: emu_engine_glue.py <engine_glue binary> [--mutants]
"""
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import emu_glue
import glue_probe
import glue_verify
from ne_unicorn import Machine

BIN = os.environ.get('ENGINE_GLUE')


def one(name):
    path = glue_probe.GAME + name
    data = open(path, "rb").read()
    if not emu_glue.engine_is_compressed(data):
        return name, "raw", ""
    real = emu_glue.real_decompress(Machine(), data)
    with tempfile.NamedTemporaryFile(delete=False) as t:
        out = t.name
    try:
        r = subprocess.run([BIN, path, out], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            return name, "engine-fail", (r.stderr.strip().splitlines() or ["exit %d" % r.returncode])[0][:150]
        eng = open(out, "rb").read()
    finally:
        os.unlink(out)
    if len(eng) < len(real):
        return name, "short", "engine buffer %d < decoded %d" % (len(eng), len(real))
    diffs = [i for i in range(len(real)) if eng[i] != real[i]]
    if diffs:
        names_, ent = glue_verify.header()
        gi = [n.lower() for n in names_].index(name.lower())
        end = max(o + sz for g, nm, sz, o in ent if g == gi)
        inside = [i for i in diffs if i < end]
        kind = "diff-in-resource" if inside else "tail-only"
        return name, kind, "%d bytes differ (%d inside resources), first at %d; last resource ends at %d, decoded length %d" % (
            len(diffs), len(inside), diffs[0], end, len(real))
    return name, "same", "decoded %d bytes, engine buffer %d" % (len(real), len(eng))


def main():
    global BIN
    BIN = BIN or sys.argv[1]
    os.environ['ENGINE_GLUE'] = BIN
    names, _ = glue_verify.header()
    counts = {}
    biggest = 0
    with Pool(8) as p:
        for name, status, detail in p.imap(one, names):
            counts[status] = counts.get(status, 0) + 1
            if status not in ("same", "raw", "tail-only"):
                print("%-12s %-14s %s" % (status.upper(), name, detail))
            if status == "same":
                biggest = max(biggest, int(detail.split()[1]))
    print("engine decompression vs the original routine, per glue file:", counts, "| largest decoded file: %d bytes" % biggest)


if __name__ == "__main__":
    main()
