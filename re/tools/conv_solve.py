#!/usr/bin/env python3
"""Find the choices that lead to the used-lines record of a save made right after the opening talk (CONV0001).

Usage (from re/): .venv/bin/python tools/conv_solve.py SAVE
Prints positions for headless.py --choose. A model of 1068:1030 and 1068:11da for this one file (no conditions,
persist or destroy, which it does not use); its answer is confirmed with save_compare.py.
"""
import collections
import sys

from emu_glue import engine_is_compressed, own_directory
from glue_probe import GAME, decompress_glue
from glue_verify import header
from save_compare import load_save


def conversation_text():
    names, _ = header()
    path = GAME + names[88]
    raw = open(path, "rb").read()
    out = decompress_glue(path) if engine_is_compressed(raw) else raw
    for name, size, off in own_directory(out):
        if name.upper() == "CONV0001.TXT":
            return out[off:off + size].decode("latin1").replace("\r", "")


nodes, order, cur, e = {}, [], None, None
for ln in conversation_text().split("\n"):
    b = ln.split(";")[0].strip()
    if "=" not in b: continue
    k, v = [t.strip() for t in b.split("=",1)]; k = k.lower()
    if k == "node": cur = nodes[v.lower()] = {"entries": [], "fall": None, "name": v}; e = None
    elif k == "fallthrough": n, t = v.split(","); cur["fall"] = (int(n), t.strip().lower())
    elif k == "entry":
        p = [t.strip().lower() for t in v.split(",")]
        e = {"name": p[0], "init": "initial" in p, "hide": [], "unhide": [], "goto": [], "i": len(order), "node": cur}
        cur["entries"].append(e); order.append(e)
    elif e is not None and k in ("hide","unhide","goto"): e[k].append(v.lower())
def show(node, fl):       # 1068:1030: the node's choices, then its fallthrough node's if too few
    out = []
    while node:
        out += [x["i"] for x in nodes[node]["entries"] if fl[x["i"]] & 5 == 1]
        n, t = nodes[node]["fall"]
        node = t if len(out) <= n and t in nodes else None
    return out
def step(fl, i):
    x = order[i]; fl = list(fl); fl[i] = 0
    find = lambda nm: [y["i"] for y in x["node"]["entries"] if y["name"] == nm]
    for nm in x["hide"]:
        for j in find(nm): fl[j] = 0
    for nm in x["unhide"]:
        for j in find(nm): fl[j] |= 1
    return tuple(fl), (x["goto"][0] if x["goto"] and x["goto"][0] in nodes else None)
start = (tuple(int(x["init"]) for x in order), "questions")
def solve(target):
    q = collections.deque([(start, [])]); seen = {start}
    while q:
        (fl, node), path = q.popleft()
        for pos, i in enumerate(show(node, fl)):
            nf, nn = step(fl, i)
            if nn is None:
                if [f & 1 for f in nf] == target: yield path + [(pos, i)]
                continue
            if (nf, nn) not in seen:
                seen.add((nf, nn)); q.append(((nf, nn), path + [(pos, i)]))
def replay(choices):
    fl, node = start
    for c in choices:
        i = show(node, fl)[c]; fl, node = step(fl, i)
    return [f & 1 for f in fl], node


if __name__ == "__main__":
    words = load_save(sys.argv[1])
    block = words[11 + 330 + 50:-1]
    assert block[0] == len(order), "not a CONV0001 record"
    for path in solve(block[1:]):
        print(" ".join("--choose %d" % c for c, _ in path))
        break
    else:
        print("no route")
