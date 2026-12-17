#!/usr/bin/env python3
"""How many speech/conversation text resources (.TXT other than CONVnnnn) have more than one non-empty line?
The original shows only the first line (cut at the first CR); the engine joins all lines (talk.cpp).
Run from re/tools with re/.venv/bin/python."""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from glue_verify import header  # noqa: E402
from glue_probe import GAME, decompress_glue  # noqa: E402
from emu_glue import own_directory, engine_is_compressed  # noqa: E402

names, _ = header()
c = collections.Counter()
ex = []
for g in range(len(names)):
    raw = open(GAME + names[g], "rb").read()
    out = decompress_glue(GAME + names[g]) if engine_is_compressed(raw) else raw
    d = own_directory(out)
    if d is None:
        continue
    for nm, sz, o in d:
        if not nm.upper().endswith(".TXT") or nm.upper().startswith("CONV"):
            continue
        body = out[o:o + sz].decode("latin1")
        lines = [x for x in body.replace("\r", "\n").split("\n") if x.strip()]
        c["files"] += 1
        if len(lines) > 1:
            c["multi_line"] += 1
            if len(ex) < 5:
                ex.append((nm, lines[:3]))
        if "\n" in body.rstrip("\r\n").replace("\r\n", ""):
            c["inner_lf"] += 1
print(dict(c))
for e in ex:
    print(" ", e)
