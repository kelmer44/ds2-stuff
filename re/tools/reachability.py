#!/usr/bin/env python3
"""Which functions of DARK0001.EXE can the running game reach?

Roots: the NE entry point, every entry-table export, and every function whose address is stored
in a data segment (jump or dispatch tables). Edges: Ghidra's calls (ledger.json), plus every
code address found through the NE relocation tables (far calls, far pointers, pushed
selector/offset pairs, offsets), with fix-up chains followed, plus near and short jumps and
calls found in 32-bit segments (Ghidra decodes those wrongly).

Usage (from re/): .venv/bin/python tools/reachability.py [--tsv re/reachability.tsv] [-v]

Limits (kept in the output): a code address built at run time (computed jumps, offsets added to a
base) is not seen; a pushed selector/offset pair is matched by looking at the immediates next to the
selector fix-up and accepting only an exact function start; Win16 callbacks that Windows calls
(window procedures, dialog procedures, timers) are found only if their address is stored with a
fix-up, which is how the compiler emits them.
"""
import json
import os
import struct
import sys
from collections import defaultdict, deque

sys.path.insert(0, os.path.dirname(__file__))
from ne_unicorn import NE  # noqa: E402

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def split(a):
    s, o = a.split(":")
    return int(s, 16), int(o, 16)


def fmt(sel, off):
    return "%04x:%04x" % (sel, off)


def load():
    ne = NE()
    led = json.load(open(os.path.join(RE, "ledger.json")))
    fn = {x["addr"]: x for x in led}
    return ne, led, fn


def import_names(ne):
    want = {}
    for s in ne.segs:
        for (st, fl, off, t1, t2) in ne.relocs(s):
            if (fl & 3) == 1:
                want.setdefault(ne.modules[t1 - 1], set()).add(t2)
    names = {}
    for line in open(os.path.join(RE, "export/imports.tsv")).read().splitlines()[1:]:
        mod, nm, _ = line.split("\t")
        names.setdefault(mod, []).append(nm)
    out = {}
    for mod, ords in want.items():
        for o, nm in zip(sorted(ords), names.get(mod, [])):
            out[(mod, o)] = nm
    return out


def chain(seg_bytes, off, additive, size):
    """Locations a relocation record patches (the record names the head of a chain)."""
    locs = [off]
    if additive or size < 2:
        return locs
    seen = set(locs)
    while True:
        nxt = struct.unpack_from("<H", seg_bytes, off)[0]
        if nxt == 0xFFFF or nxt in seen or nxt + size > len(seg_bytes):
            return locs
        locs.append(nxt)
        seen.add(nxt)
        off = nxt


SRC_SIZE = {2: 2, 3: 4, 5: 2, 11: 6, 13: 4, 0: 1}


def main():
    verbose = "-v" in sys.argv
    tsv = None
    if "--tsv" in sys.argv:
        tsv = sys.argv[sys.argv.index("--tsv") + 1]
    ne, led, fn = load()
    starts = defaultdict(dict)            # seg number -> {offset: addr}
    ranges = defaultdict(list)            # seg number -> [(start, end, addr)]
    for x in led:
        sel, off = split(x["addr"])
        n = (sel - 0x1000) // 8 + 1
        starts[n][off] = x["addr"]
        ranges[n].append((off, off + max(x["size"], 1), x["addr"]))
    for n in ranges:
        ranges[n].sort()

    def owner(n, off):
        best = None
        for a, b, addr in ranges[n]:
            if a <= off < b:
                return addr
            if a <= off:
                best = addr
        return best          # code after the sized body (padding or an unsized tail): nearest preceding function

    segn = {s["n"]: s for s in ne.segs}
    code_segs = {s["n"] for s in ne.segs if not (s["flags"] & 1)}
    use32 = {s["n"] for s in ne.segs if s["flags"] & 0x2000}

    edges = defaultdict(set)              # addr -> {addr}
    why = defaultdict(dict)               # (src, dst) -> kind
    data_roots = {}                       # addr -> description
    imports_of = defaultdict(set)         # addr -> {(module, name)}
    inames = import_names(ne)

    def add(src, dst, kind):
        if src == dst:
            return
        edges[src].add(dst)
        why[src].setdefault(dst, kind)

    # 1. Ghidra's calls
    for x in led:
        for c in x["callees"]:
            if c in fn:
                add(x["addr"], c, "ghidra call")

    # 2. relocations
    for s in ne.segs:
        sb = ne.seg_bytes(s)
        for (st, fl, off, t1, t2) in ne.relocs(s):
            kind = fl & 3
            stype = st & 0xF
            if kind in (1, 2):
                nm = inames.get((ne.modules[t1 - 1], t2), "ordinal %d" % t2) if kind == 1 else "name@%x" % t2
                for loc in chain(sb, off, bool(fl & 4), SRC_SIZE.get(stype, 2)):
                    src = owner(s["n"], loc) if s["n"] in code_segs else None
                    if src:
                        imports_of[src].add((ne.modules[t1 - 1], nm))
                continue
            if kind != 0:
                continue
            if t1 == 0xFF:
                if t2 not in ne.entries:
                    continue
                tn, toff = ne.entries[t2]
            else:
                tn, toff = t1, t2
            if tn not in code_segs:
                continue
            for loc in chain(sb, off, bool(fl & 4), SRC_SIZE.get(stype, 2)):
                src = owner(s["n"], loc) if s["n"] in code_segs else None
                where = "data seg %d:%04x" % (s["n"], loc)
                if stype == 2:           # selector only: find the offset next to it
                    dst = None
                    if loc >= 3 and sb[loc - 3] == 0x9A:
                        o = struct.unpack_from("<H", sb, loc - 2)[0]
                        dst, k = starts[tn].get(o), "far call"
                    if dst is None:
                        for d in (-3, 3, -2, 2, -4, 4, 5, -5):
                            p = loc + d
                            if 0 <= p <= len(sb) - 2:
                                o = struct.unpack_from("<H", sb, p)[0]
                                if o in starts[tn]:
                                    dst, k = starts[tn][o], "pushed selector:offset"
                                    break
                    if dst is None:
                        continue
                    toff = int(dst.split(":")[1], 16)
                else:
                    dst = starts[tn].get(toff)
                    k = "far pointer" if stype in (3, 11) else "offset"
                    if dst is None:
                        continue
                if src:
                    add(src, dst, k)
                else:
                    data_roots.setdefault(dst, where)

    # 3. 32-bit segments: Ghidra decodes them wrongly, so scan with capstone
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        md.detail = False
        for n in sorted(use32):
            sb = ne.seg_bytes(segn[n])
            for a, b, addr in ranges[n]:
                for ins in md.disasm(sb[a:b], a):
                    if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
                        t = int(ins.op_str, 16)
                        if t in starts[n]:
                            add(addr, starts[n][t], "32-bit near " + ins.mnemonic)
    except ImportError:
        print("capstone missing: 32-bit segments scanned by Ghidra edges only", file=sys.stderr)

    # 4. 16-bit near/short jumps that leave a function (tail calls)
    for n in sorted(code_segs - use32):
        sb = ne.seg_bytes(segn[n])
        for a, b, addr in ranges[n]:
            p = a
            # a plain scan for E9 rel16 whose target is another function's start; reported as weak edges
            while p < min(b, len(sb)) - 2:
                if sb[p] == 0xE9:
                    rel = struct.unpack_from("<h", sb, p + 1)[0]
                    t = (p + 3 + rel) & 0xFFFF
                    if t in starts[n] and starts[n][t] != addr and not (a <= t < b):
                        add(addr, starts[n][t], "near jump (weak)")
                p += 1

    # roots
    roots = {}
    ep = fmt(segn[ne.cs]["sel"], ne.ip)
    roots[starts[ne.cs].get(ne.ip, ep)] = "entry point"
    for o, (n, off) in ne.entries.items():
        a = starts[n].get(off)
        if a:
            roots.setdefault(a, "export %d" % o)
    for a, wh in data_roots.items():
        roots.setdefault(a, "address stored at " + wh)

    # walk
    seen, parent, q = {}, {}, deque()
    for a, r in roots.items():
        seen[a] = r
        q.append(a)
    while q:
        a = q.popleft()
        for b in sorted(edges.get(a, ())):
            if b not in seen:
                seen[b] = why[a][b]
                parent[b] = a
                q.append(b)

    # transitive imports
    def trans(a, memo={}):
        if a in memo:
            return memo[a]
        memo[a] = set(imports_of.get(a, ()))
        out = set(memo[a])
        stack, vis = [a], {a}
        while stack:
            u = stack.pop()
            for v in edges.get(u, ()):
                if v not in vis:
                    vis.add(v)
                    out |= imports_of.get(v, set())
                    stack.append(v)
        memo[a] = out
        return out

    rows = []
    for x in sorted(led, key=lambda x: split(x["addr"])):
        a = x["addr"]
        path = []
        c = a
        while c in parent:
            c = parent[c]
            path.append(c)
        callers = sorted(b for b in edges if a in edges[b])
        rows.append({
            "addr": a, "name": x["name"], "cluster": x["cluster"], "size": x["size"],
            "reachable": a in seen, "via": seen.get(a, ""),
            "root": roots.get(a, ""), "depth": len(path),
            "callers": callers, "direct_imports": sorted(n for m, n in imports_of.get(a, ())),
            "trans_imports": sorted("%s.%s" % mn for mn in trans(a)),
        })
    nr = sum(r["reachable"] for r in rows)
    print("functions %d, reachable %d, unreachable %d" % (len(rows), nr, len(rows) - nr))
    print("roots: %d (entry point 1, exports %d, data-table addresses %d)" % (
        len(roots), len(ne.entries), len(data_roots)))
    unreach = [r for r in rows if not r["reachable"]]
    for r in unreach:
        print("UNREACHED %s %s [%s] callers=%s" % (r["addr"], r["name"], r["cluster"], ",".join(r["callers"])))
    if tsv:
        with open(os.path.join(os.path.dirname(RE), tsv), "w") as f:
            f.write("addr\tname\tcluster\tsize\treachable\tvia\troot\tdepth\tcallers\tdirect_imports\ttrans_imports\n")
            for r in rows:
                f.write("\t".join([r["addr"], r["name"], r["cluster"], str(r["size"]), "yes" if r["reachable"] else "no",
                                   r["via"], r["root"], str(r["depth"]), ",".join(r["callers"]),
                                   ",".join(r["direct_imports"]), ",".join(r["trans_imports"])]) + "\n")
    json.dump({"roots": roots, "rows": rows}, open(os.path.join(RE, "reachability.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
