#!/usr/bin/env python3
"""Entries of the conversation files with more than one line of the same list kind (goto, hide, unhide, destroy, assign).
The original builds an entry's lists by inserting at the head (reverse file order); the engine keeps file order.
Run from re/tools with re/.venv/bin/python."""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from glue_verify import header  # noqa: E402
from glue_probe import GAME, decompress_glue  # noqa: E402
from emu_glue import own_directory, engine_is_compressed  # noqa: E402

names, _ = header()
raw = open(GAME + names[88], "rb").read()
out = decompress_glue(GAME + names[88]) if engine_is_compressed(raw) else raw
multi = collections.Counter()
ex = {}
entries = 0
for nm, sz, o in own_directory(out):
    if not nm.upper().startswith("CONV"):
        continue
    cur = None
    for ln in out[o:o + sz].decode("latin1").replace("\r", "\n").split("\n"):
        body = ln.split(";")[0].strip()
        if "=" not in body:
            continue
        k, v = body.split("=", 1)
        k, v = k.strip().lower(), v.strip()
        if k in ("entry", "node"):
            if cur is not None:
                for kind, items in cur.items():
                    if len(items) > 1:
                        cond = sum(1 for x in items if x.startswith("("))
                        multi[(kind, "with a condition" if cond else "no condition")] += 1
                        ex.setdefault((kind, cond > 0), (nm, items[:3]))
            cur = collections.defaultdict(list) if k == "entry" else None
            entries += k == "entry"
        elif cur is not None and k in ("goto", "hide", "unhide", "destroy", "assign"):
            cur[k].append(v)
print("entries", entries)
for (kind, c), n in sorted(multi.items()):
    print("%-8s %-17s %4d entries with more than one line; e.g. %s" % (kind, c, n, ex.get((kind, c == "with a condition"))))
