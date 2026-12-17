#!/usr/bin/env python3
"""Which functions of DARK0001.EXE do the Unicorn tests really execute?

Runs each emu_*.py test with a basic-block hook on the emulated machine and writes the functions whose code ran
to re/emu_coverage.json ({test: [function addresses]}). A function counts as executed when a basic block that
starts inside its body ran. This says the original code was run by the test, not that the test compared its result:
the comparison is described in the contract and in the test's result file.

Usage (from re/): .venv/bin/python tools/emu_coverage.py
"""
import glob
import json
import os
import runpy
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RE = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# test script -> arguments for a short, representative run (the full corpus is already covered by the test's own run)
TESTS = {
    "emu_gfile": [],
    "emu_variables": [],
    "emu_numlist": [],
    "emu_scale": [],
    "emu_glue": ["/Users/gabriel/Desktop/ags/DARKSEED2/GL00_002.000"],
}


def worker(test, out):
    import ne_unicorn
    from unicorn import UC_HOOK_BLOCK
    seen = set()
    f = open(out, "a")

    def cb(uc, addr, size, user):
        if addr in seen:
            return
        seen.add(addr)
        f.write("%x\n" % addr)
        f.flush()

    orig = ne_unicorn.Machine._setup_cpu

    def patched(self):
        orig(self)
        lo = ne_unicorn.SEG_LIN0
        self.uc.hook_add(UC_HOOK_BLOCK, cb, begin=lo, end=lo + 31 * ne_unicorn.SEG_STRIDE)

    ne_unicorn.Machine._setup_cpu = patched
    if test == "emu_glue":      # the test runs its machines in worker processes that do not inherit the hook
        import emu_glue
        emu_glue.real_decompress(ne_unicorn.Machine(), open(TESTS[test][0], "rb").read())
        return
    sys.argv = [test + ".py"] + TESTS[test]
    runpy.run_path(os.path.join(HERE, test + ".py"), run_name="__main__")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--worker":
        return worker(sys.argv[2], sys.argv[3])
    import json as _j
    from ne_unicorn import SEG_LIN0, SEG_STRIDE
    led = _j.load(open(os.path.join(RE, "ledger.json")))
    ranges = {}
    for x in led:
        s, o = [int(v, 16) for v in x["addr"].split(":")]
        ranges.setdefault((s - 0x1000) // 8 + 1, []).append((o, o + max(x["size"], 1), x["addr"]))
    result = {}
    for test in TESTS:
        out = os.path.join(RE, "captures", "cov_%s.txt" % test)
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--worker", test, out],
                           capture_output=True, text=True, cwd=RE)
        if r.returncode != 0:
            print(test, "FAILED:", r.stderr[-400:])
            continue
        funcs = set()
        for line in open(out):
            lin = int(line, 16) - SEG_LIN0
            n, off = lin // SEG_STRIDE + 1, lin % SEG_STRIDE
            for a, b, addr in ranges.get(n, []):
                if a <= off < b:
                    funcs.add(addr)
        result[test] = sorted(funcs)
        print("%-14s %3d functions executed" % (test, len(funcs)))
    json.dump(result, open(os.path.join(RE, "emu_coverage.json"), "w"), indent=1)
    for f in glob.glob(os.path.join(RE, "captures", "cov_*.txt")):
        os.remove(f)


if __name__ == "__main__":
    main()
