#!/usr/bin/env python3
"""Assign every function of DARK0001.EXE an oracle class from reachability, imports and the Unicorn coverage.

Reads re/reachability.json (tools/reachability.py), re/emu_coverage.json (tools/emu_coverage.py), the contracts
(entries a test compares) and the engine-map verdicts. Writes re/oracles.tsv. Run from re/ with .venv/bin/python.

Classes:
  dead               no reference anywhere in the executable (see reachability.py for what that covers)
  compared           the routine is the target of a Unicorn test that compares its result (contract says so)
  executed           the original code ran inside a Unicorn test, but only as a helper of a compared routine
  unicorn-next       can be run in Unicorn: everything it reaches is modelled or is a small stand-in (memory, files, strings, profile)
  runtime-trace      needs Windows (window, GDI/WinG, audio, MCI, input) or whole-game state: oracle is the trace-compare
                     checkpoints in DOSBox-X and the engine, or a human observation
  c-runtime          Microsoft C runtime routine, replaced by the platform; exercised through its callers
"""
import glob
import json
import os
import re
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IGNORE = {"KERNEL.FATALEXIT", "KERNEL.FATALAPPEXIT"}       # stack-overflow and abort paths of the C runtime
MODELLED = {"GLOBALALLOC", "GLOBALFREE", "GLOBALLOCK", "GLOBALUNLOCK", "_LOPEN", "_LCLOSE", "_LREAD", "_HREAD", "_LLSEEK",
            "LSTRCPY", "LSTRCAT", "LSTRCPYN", "LSTRLEN", "LSTRCMP", "LSTRCMPI", "HMEMCPY", "LOCKSEGMENT", "UNLOCKSEGMENT", "DOS3CALL"}
CHEAP = {"ALLOCSELECTOR", "FREESELECTOR", "GETSELECTORBASE", "GETSELECTORLIMIT", "SETSELECTORBASE", "SETSELECTORLIMIT",
         "GLOBALREALLOC", "GLOBALSIZE", "GLOBALHANDLE", "LOCALALLOC", "LOCALFREE", "LOCALLOCK", "LOCALUNLOCK", "LOCALREALLOC",
         "LOCALSIZE", "_HWRITE", "GETPRIVATEPROFILEINT", "GETPRIVATEPROFILESTRING", "WRITEPRIVATEPROFILESTRING", "_WSPRINTF",
         "GETTICKCOUNT", "TIMEGETTIME", "OUTPUTDEBUGSTRING", "GETDOSENVIRONMENT", "GETMODULEFILENAME", "OPENFILE", "GETVERSION",
         "__AHINCR", "__AHSHIFT", "HMEMCPY",
         "MESSAGEBOX", "MESSAGEBEEP", "INTERSECTRECT", "DELETEOBJECT", "SETCURSOR"}   # error boxes recorded; rectangle maths; no-ops


def main():
    reach = json.load(open(os.path.join(RE, "reachability.json")))["rows"]
    cov = json.load(open(os.path.join(RE, "emu_coverage.json")))
    executed = {}
    for t, fs in cov.items():
        for a in fs:
            executed.setdefault(a, []).append(t)
    compared = {}
    for f in glob.glob(os.path.join(RE, "contracts", "*.md")):
        txt = open(f).read()
        addr = "%s:%s" % tuple(os.path.basename(f)[:-3].split("_"))
        m = re.search(r"Unicorn run[^\n]*|Validation:\*?\*? Unicorn run[^\n]*", txt)
        if m:
            tests = re.findall(r"emu_[a-z_]+\.py", m.group(0))
            compared[addr] = tests
    ver = {}
    for f in glob.glob(os.path.join(RE, "engine_map", "*.tsv")):
        for l in open(f):
            if l.startswith("#") or not l.strip():
                continue
            p = l.rstrip("\n").split("\t")
            ver[p[0]] = p[1]
    out = []
    for r in reach:
        a = r["addr"]
        imps = {i for i in r["trans_imports"] if i not in IGNORE}
        names = {i.split(".", 1)[1] for i in imps}
        if not r["reachable"]:
            cls, why = "dead", "no reference in the call graph or in any relocation"
        elif a in compared:
            cls, why = "compared", ",".join(compared[a])
        elif a in executed:
            cls, why = "executed", ",".join(executed[a])
        elif r["cluster"] == "startup and C runtime":
            cls, why = "c-runtime", "exercised through its callers"
        elif names <= (MODELLED | CHEAP):
            cls = "unicorn-next"
            need = sorted(names - MODELLED)
            why = ("needs stand-ins for: " + ",".join(need)) if need else "all imports already modelled"
        else:
            cls = "runtime-trace"
            why = "needs: " + ",".join(sorted(names - MODELLED - CHEAP)[:6]) + ("..." if len(names - MODELLED - CHEAP) > 6 else "")
        out.append((a, r["name"], r["cluster"], ver.get(a, "runtime"), cls, why))
    with open(os.path.join(RE, "oracles.tsv"), "w") as f:
        f.write("addr\tname\tcluster\tverdict\toracle\tdetail\n")
        for o in out:
            f.write("\t".join(o) + "\n")
    import collections
    print(collections.Counter(o[4] for o in out))
    by = collections.defaultdict(collections.Counter)
    for o in out:
        by[o[2]][o[4]] += 1
    for k, v in sorted(by.items()):
        print("%-34s %s" % (k, dict(v)))


if __name__ == "__main__":
    main()
