#!/usr/bin/env python3
"""Which conversation-script commands occur at which level (top, node, entry) in the CONVnnnn.TXT files, and the shapes of
goto/assign/hide values. Conversation files are in the glue files and found through each glue file's own directory.
Run from re/tools with re/.venv/bin/python; takes a few minutes."""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from glue_verify import header  # noqa: E402
from glue_probe import GAME, decompress_glue  # noqa: E402
from emu_glue import own_directory, engine_is_compressed  # noqa: E402

names, _ = header()
lv = collections.Counter()
shapes = collections.defaultdict(collections.Counter)
ex = {}
files = 0
for g in range(len(names)):
    raw = open(GAME + names[g], "rb").read()
    out = decompress_glue(GAME + names[g]) if engine_is_compressed(raw) else raw
    d = own_directory(out)
    if d is None:
        continue
    for nm, sz, o in d:
        if not (nm.upper().startswith("CONV") and nm.upper().endswith(".TXT")):
            continue
        files += 1
        level = "top"
        for ln in out[o:o + sz].decode("latin1").replace("\r", "\n").split("\n"):
            body = ln.split(";")[0].strip()
            if "=" not in body:
                continue
            k, v = body.split("=", 1)
            k = k.strip().lower()
            v = v.strip()
            if k == "node":
                level = "node"
            elif k == "entry":
                level = "entry"
            lv[(level, k)] += 1
            ex.setdefault((level, k), (nm, body[:70]))
            if k in ("goto", "hide", "unhide", "destroy"):
                shapes[k]["(cond) target" if v.startswith("(") else "target only"] += 1
            if k in ("goto", "hide", "unhide", "destroy") and v.startswith("("):
                cond = v[1:v.rfind(")")]
                shapes["condition"][("negated name" if cond.startswith("!") else "single name") if re.fullmatch(r"[A-Za-z0-9_!]+", cond) else "has operator/space/paren"] += 1
                if not re.fullmatch(r"[A-Za-z0-9_!]+", cond):
                    ex.setdefault(("cond", cond), (nm, body[:80]))
            if k == "assign":
                vv = v.split(",", 1)[-1].strip()
                shapes["assign value"]["number" if re.fullmatch(r"-?\d+", vv) else ("name/other: " + vv)] += 1
                shapes["assign"]["speaker" if v.lower().startswith("speaker") else ("expr with operator" if re.search(r"[+\-*/<>=&|^]", v.split(",", 1)[-1]) else "plain")] += 1
print("files", files)
for (level, k), c in sorted(lv.items()):
    print("%-6s %-12s %6d  e.g. %s" % (level, k, c, ex[(level, k)]))
for kk, vv in ex.items():
    if kk[0] == "cond": print("  complex condition:", vv)
for k, c in shapes.items():
    print(k, dict(c))
