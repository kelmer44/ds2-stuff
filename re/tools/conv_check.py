#!/usr/bin/env python3
"""Compare how conversation entries come and go (hide, unhide, destroy, persist, goto, assign) in the engine and in the original.

Usage (from re/): .venv/bin/python tools/conv_check.py [--orig-cache FILE]
Both sides first play the opening talk, so the game variables are the same. Then, for each conversation and a few seeds, the engine
plays the conversation on its own with a random choice of entry (driver command `convtest`) and the original's own dialog
(1068:2a72 load, 1068:15b8 dialog, as emu_conv.py does) is given the same picks. The lists of entry texts offered at each step must
be equal. Exit status 0 if all are."""
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
CHOOSE = "0 2 1 0 0 0 1 0 1".split()
CONVS = [c for c in os.environ.get("CONVS", "CONV0007,CONV0003,CONV0010,CONV0016,CONV0013").split(",")]
SEEDS = [int(x) for x in os.environ.get("SEEDS", "1,2").split(",")]


def norm(t):
    return " ".join(t.split())


def engine():
    script = ["title", "click 315 225"] + ["choose " + c for c in CHOOSE] + ["idle"]
    script += ["convtest %s %d" % (c, s) for c in CONVS for s in SEEDS] + ["quit"]
    path = os.path.join(OUT, "conv_check.txt")
    open(path, "w").write("\n".join(script) + "\n")
    if subprocess.run([os.path.join(RE, "harness", "run.sh"), path]).returncode:
        return None
    return [json.loads(l) for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"convtest"' in l]


def original(runs):
    import headless
    import struct
    sys.argv = [sys.argv[0], "--ticks", "14000", "--click", "40:315:225"] + sum((["--choose", c] for c in CHOOSE), [])
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        m = headless.main()
    m.max_ticks = 10 ** 9
    hwnd = next(iter(m.windows))
    result = []
    for r in runs:
        picks = [s["pick"] for s in r["steps"]]
        block = m.global_alloc(32)
        m.write(block, 0, r["name"].encode() + b"\0")
        seen = len(m.log)
        m.max_ticks = m.ticks + 20000      # a conversation that does not end in this time is given up
        print("original: %s with %d picks" % (r["name"], len(picks)), flush=True)
        m.choices = list(picks)
        m.callback((0x1000 + 8 * 13, 0x2a72), [(block, 2), (0, 2)])
        try:
            m.callback((0x1000 + 8 * 13, 0x15b8), [(hwnd, 2)])
        except headless.Stop as stop:
            print("   stopped: %s" % stop, flush=True)
        lists = []
        for _, kind, text in m.log[seen:]:
            if kind == "choice" and not text.startswith("picked"):
                lists.append([norm(t.split(":", 1)[1]) for t in text.split(" | ")])
        result.append(lists)
        off, sel = struct.unpack("<HH", m.read(m.dgroup, 0x5cba, 4))
        m.callback((0x1000 + 8 * 13, 0x2d64), [(sel, 2), (off, 2)])      # saves the entry flags of this conversation
    return result


def main():
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    eng = engine()
    if not eng:
        print("INCOMPLETE: the engine run failed")
        return 2
    if cache and os.path.exists(cache):
        orig = json.load(open(cache))
    else:
        orig = original(eng)
        if cache:
            json.dump(orig, open(cache, "w"))
    same = differ = 0
    for r, o in zip(eng, orig):
        e = [[norm(t) for t in s["list"]] for s in r["steps"]]
        if e == o:
            same += 1
        else:
            differ += 1
            first = next((i for i in range(max(len(e), len(o))) if i >= len(e) or i >= len(o) or e[i] != o[i]), 0)
            print("  %s: step %d differs: engine %s, original %s" % (r["name"], first, e[first] if first < len(e) else None, o[first] if first < len(o) else None))
    print("conversation runs %d: same %d, differ %d" % (len(eng), same, differ))
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
