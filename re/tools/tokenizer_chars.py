#!/usr/bin/env python3
"""Do the room/object files (.DAT, glue file gl00_scr.000, stored uncompressed) contain what the engine's tokenizer
(DATFile: split on single spaces, strip one trailing comma) handles differently from the original's helpers
(1060:0188 / 1060:0222: skip spaces and commas, end on space, comma, tab; words also end on class-0 characters)?
Counts per feature over every key=value line (comments after ';' removed). Run from re/tools with re/.venv/bin/python."""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from glue_probe import GAME  # noqa: E402

data = open(GAME + (sys.argv[1] if len(sys.argv) > 1 else "gl00_scr.000"), "rb").read()
stats = collections.Counter()
ex = {}
cls0 = collections.defaultdict(collections.Counter)
bykey = collections.Counter()
for raw in re.split(rb"[\r\n]+", data):
    ln = raw.split(b";")[0].decode("latin1")
    if "=" not in ln or not re.match(r"^\s*[A-Za-z_0-9]+\s*=", ln):
        continue
    key, args = ln.split("=", 1)
    stats["lines"] += 1
    kc = None
    for name, rx in (("tab", r"\t"), ("comma_no_space", r",[^ ]"), ("lead_comma", r"^\s*,"), ("double_comma", r",,"), ("space_comma", r" ,")):
        if re.search(rx, args):
            stats[name] += 1
            bykey[(name, key.strip().lower())] += 1
            ex.setdefault(name, (key.strip(), args.strip()[:60]))
    bad = set(c for c in args if not (c.isalnum() or c in " ,_!+-*/=&|()"))
    if bad:
        cls0[key.strip().lower()].update(bad)
print(dict(stats))
for k, v in ex.items():
    print("  e.g.", k, v)
print("class-0 characters inside arguments, by key:")
for k, c in sorted(cls0.items(), key=lambda kv: -sum(kv[1].values()))[:15]:
    print("  %-14s %r x%d" % (k, "".join(sorted(c)), sum(c.values())))
print("lines with the difference, by feature and key:")
for (n, k), c in sorted(bykey.items(), key=lambda kv: -kv[1]):
    print("  %-15s %-12s %d" % (n, k, c))
