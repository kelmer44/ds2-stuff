#!/usr/bin/env python3
"""Run a session in the headless original and write what the player would see and hear, in order.

Usage (from re/): .venv/bin/python tools/channels_orig.py OUT.jsonl headless-args...   (the args of tools/headless.py)
One JSON line per event: {"clock": ms, "kind": "text|wave|mci|choice|input", "text": ...}. Only those kinds are kept.
"""
import contextlib
import io
import json
import os
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RE + "/tools")
import headless

out = sys.argv[1]
sys.argv = [sys.argv[0]] + sys.argv[2:]
with contextlib.redirect_stdout(io.StringIO()):
    m = headless.main()
with open(out, "w") as f:
    for clock, kind, text in m.events:
        if kind in ("text", "wave", "mci", "choice", "input", "file"):
            f.write(json.dumps({"clock": clock, "kind": kind, "text": text}, ensure_ascii=False) + "\n")
print(len(m.events), "events, last clock", m.clock)
