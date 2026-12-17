#!/usr/bin/env python3
"""Collect the distinct argument strings of Sequence=, PosX=, PosY= and ScaleVal= lines (room and object .DAT files)
and report how often the characters the engine's tokenizer handles differently occur in them.
The text is searched in the decoded glue files directly (no directory), so file boundaries do not matter.
Usage: numlist_lines.py out.json [glue-file-name ...]   (default: every glue file; takes a few minutes)"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from glue_verify import header  # noqa: E402
from glue_probe import GAME, decompress_glue  # noqa: E402
from emu_glue import engine_is_compressed  # noqa: E402

KEYS = ("sequence", "posx", "posy", "scaleval")
names, _ = header()
wanted = sys.argv[2:] or names
found = {k: set() for k in KEYS}
stats = collections.Counter()
LINE = re.compile(rb"(?i)(?:^|[\r\n\0])[ \t]*(sequence|posx|posy|scaleval)[ \t]*=([^\r\n;]*)")
for name in wanted:
    raw = open(GAME + name, "rb").read()
    out = decompress_glue(GAME + name) if engine_is_compressed(raw) else raw
    for m in LINE.finditer(out):
        arg = m.group(2).decode("latin1").strip()
        found[m.group(1).decode().lower()].add(arg)
        stats["lines"] += 1
        for key, rx in (("tab", r"\t"), ("comma_no_space", r",[^ ]"), ("lead_comma", r"^,"), ("double_comma", r",,"), ("space_comma", r" ,"),
                        ("other_char", r"[^0-9 ,()\-]")):
            if re.search(rx, arg):
                stats[key] += 1
json.dump({k: sorted(v) for k, v in found.items()}, open(sys.argv[1], "w"), indent=0)
print({k: len(v) for k, v in found.items()}, dict(stats))
