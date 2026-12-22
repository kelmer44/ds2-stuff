#!/usr/bin/env python3
"""Compare the engine's condition and change code (Variables::evalCondition / evalChange, run through the driver's `vartest`
command) with the original's (1060:0652 parse, 1060:0846 test, 1060:092e apply, run in Unicorn by emu_variables.py).

Usage (from re/): .venv/bin/python tools/var_check.py [--orig-cache FILE]
The same term texts and initial values as emu_variables.py (every prefix, "=NAME,n", unknown names, lists of several terms, an empty
text, eleven terms) on 25 variables, first the condition result and then the values after the change. Exit status 0 if all are equal."""
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
import emu_variables as ev

OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
CASES = [(t, a) for t in ev.cases() for a in ev.VALUES]


def initial(a):
    vals = [0] * len(ev.NAMES)
    for j in (21, 22, 23, 24):
        vals[j] = a if j == 21 else (a + j) & 0xFFFF
    return vals


def original():
    orig = ev.Original()
    out = []
    for text, a in CASES:
        _, words = orig.parse(text)
        vals = initial(a)
        orig.set_values(vals)
        t = orig.test(words)
        orig.set_values(vals)
        orig.apply(words)
        out.append([t, orig.get_values()[:25]])
    return out


def engine():
    script = ["title"] + ["vartest %s %d" % (t.encode().hex() or "20", a) for t, a in CASES] + ["quit"]
    # (an empty text is sent as one space: the same, as spaces are separators)
    path = os.path.join(OUT, "var_check.txt")
    open(path, "w").write("\n".join(script) + "\n")
    if subprocess.run([os.path.join(RE, "harness", "run.sh"), path]).returncode:
        return None
    rows = [json.loads(l) for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"vartest"' in l]
    return [[r["cond"], r["after"]] for r in rows]


def main():
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    if cache and os.path.exists(cache):
        a = json.load(open(cache))
    else:
        a = original()
        if cache:
            json.dump(a, open(cache, "w"))
    b = engine()
    if b is None or len(b) != len(CASES):
        print("INCOMPLETE: the engine run failed or gave %s results" % (None if b is None else len(b)))
        return 2
    test_bad, change_bad = [], []
    for case, x, y in zip(CASES, a, b):
        if x[0] != y[0]:
            test_bad.append((case, x[0], y[0]))
        if x[1] != y[1]:
            change_bad.append((case, [(i, p, q) for i, (p, q) in enumerate(zip(x[1], y[1])) if p != q][:3]))
    print("variable cases %d (%d texts x %d values): conditions differ %d, changes differ %d" % (
        len(CASES), len(CASES) // len(ev.VALUES), len(ev.VALUES), len(test_bad), len(change_bad)))
    for c in test_bad[:5]:
        print("  condition", c)
    for c in change_bad[:5]:
        print("  change", c)
    return 1 if (test_bad or change_bad) else 0


if __name__ == "__main__":
    sys.exit(main())
