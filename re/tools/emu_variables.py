#!/usr/bin/env python3
"""Game-variable conditions and changes: the original routines (1060:0652 parse_terms, 1060:0846 test_terms,
1060:092e apply_terms) run in Unicorn, compared with (a) a model written from the contract and (b) a Python
transcription of the engine's Variables::evalConditionPart / evalChangePart (engines/darkseed2/variables.cpp).

(a) must equal the original on every case (it validates harness and contract; wrong variants of it must be caught).
(b) is expected to differ: every difference is a finding for PORT_WORKLIST rows P006-P009.

Run from re/tools with re/.venv/bin/python. `--mutants` also runs the wrong variants of the contract model.
"""
import itertools
import struct
import sys

import win16_stubs
from ne_unicorn import Machine, SCRATCH_SEL

NAMES = ["!Dummy"] + ["AAAAAAAAAAA%02d" % i for i in range(1, 21)] + ["ALPHA", "BETA", "GAMMA", "ZETA"]
TEXT_OFF = 0x8000      # near text buffer inside the data segment (checked to be unused)
WORDS_OFF = 0x1000     # word lists live in the scratch segment
VALUES = [0, 1, 2, 3, 7, 31, 32, 200, 255, 300, 0x7FFF, 0x8000, 0xFFFF]   # 0xFFFF is -1 as a signed 16-bit value
CONST = [0, 1, 2, 5, 31, 32, 40]


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


class Original:
    def __init__(self):
        self.m = Machine()
        win16_stubs.install(self.m)
        m = self.m
        assert m.read(m.dgroup, TEXT_OFF, 256) == bytes(256), "text buffer area is not free"
        for i, n in enumerate(NAMES):
            m.write(0x10E0, 0x05F0 + 25 * i, n.encode().ljust(25, b"\0"))
        m.write(m.dgroup, 0x5CDA, struct.pack("<H", len(NAMES)))
        # start-up (1028:03d0) builds the character-class table at DS:5d0e; written here from its contract
        cls = bytearray(256)
        for c in range(256):
            ch = chr(c)
            v = 0
            if "a" <= ch <= "z":
                v |= 1
            if "A" <= ch <= "Z" or ch == "_":
                v |= 2
            if "0" <= ch <= "9" or ch == "!":
                v |= 4
            if ch in "+-*/=&|()":
                v |= 8
            if ch in " ,\t\0":
                v |= 0x10
            cls[c] = v
        m.write(m.dgroup, 0x5D0E, bytes(cls))
        m.write(m.dgroup, 0x92B4, bytes(c if not (97 <= c <= 122) else c - 32 for c in range(256)))

    def set_values(self, values):
        for i, v in enumerate(values):
            self.m.write(self.m.dgroup, 0x5E14 + 2 * i, struct.pack("<H", v & 0xFFFF))

    def get_values(self):
        return [struct.unpack("<H", self.m.read(self.m.dgroup, 0x5E14 + 2 * i, 2))[0] for i in range(len(NAMES))]

    def parse(self, text):
        m = self.m
        m.write(m.dgroup, TEXT_OFF, text.encode() + b"\0")
        m.write(SCRATCH_SEL, WORDS_OFF, bytes(40))
        n, _ = m.call_far(0x1060, 0x0652, [(SCRATCH_SEL, 2), (WORDS_OFF, 2), (TEXT_OFF, 2)])
        words = list(struct.unpack("<10H", m.read(SCRATCH_SEL, WORDS_OFF, 20)))
        return n & 0xFFFF, words

    def put_words(self, words):
        w = (list(words) + [0] * 12)[:12]
        self.m.write(SCRATCH_SEL, WORDS_OFF, struct.pack("<12H", *w))

    def test(self, words):
        self.put_words(words)
        ax, _ = self.m.call_far(0x1060, 0x0846, [(SCRATCH_SEL, 2), (WORDS_OFF, 2)])
        return ax & 0xFFFF

    def apply(self, words):
        self.put_words(words)
        self.m.call_far(0x1060, 0x092E, [(SCRATCH_SEL, 2), (WORDS_OFF, 2)])


# ---- (a) model written from the contract -----------------------------------------------------------------
PREFIX_OP = {"": 0, "!": 1, "*": 2, "+": 3, "-": 4, "^": 5, "@": 6, "/": 7}
VARIANT = None


def next_token(text):
    """1060:0222: skip spaces and commas (not tabs), take up to a space, comma, tab or the end."""
    text = text.lstrip(" ,")
    end = 0
    while end < len(text) and text[end] not in " ,\t":
        end += 1
    return text[:end], text[end:]


def contract_parse(text):
    words = []
    while len(words) < 10:
        tok, text = next_token(text)
        if not tok:
            break
        if tok[0] == "=":
            val, text = next_token(text)
            name = tok[1:]
            idx = NAMES.index(name) if name in NAMES else 0
            words.append(0x8000 | ((int(val) & 31) << 10) | idx)
        else:
            p = tok[0] if tok[0] in "!*+-^@/" else ""
            name = tok[len(p):]
            idx = NAMES.index(name) if name in NAMES else 0
            op = PREFIX_OP[p]
            if VARIANT == "swap *,+" and op in (2, 3):
                op = 5 - op
            words.append(idx | (op << 12))
    return len(words), words + [0] * (10 - len(words))


def contract_test(words, values):
    if not words or words[0] == 0:
        return 0
    for w in words[:10]:
        if w == 0:
            break
        v = s16(values[w & 0x3FF])
        if w & 0x8000:
            ok = v == ((w >> 10) & 31)
        elif w & 0xC00:
            ok = True
        else:
            op = (w >> 12) & 7
            ok = [v == 1, v == 0, v == 2, v >= 1, v <= 1, v >= 2, v <= 2, True][op]
            if VARIANT == "<= as <" and op == 4:
                ok = v < 1
        if not ok:
            return 0
    return 1


def contract_apply(words, values):
    values = list(values)
    for w in words[:10]:
        if w == 0:
            break
        i = w & 0x3FF
        v = s16(values[i])
        if w & 0x8000:
            nv = (w >> 10) & 31
        elif w & 0xC00:
            continue
        else:
            op = (w >> 12) & 7
            nv = [1, 0, 2, v + 1, v - 1, v + 2, v - 2, 1 if v == 0 else 0][op]
            if VARIANT == "no wrap" and op == 3:
                nv = min(nv, 0x7FFF)
        values[i] = nv & 0xFFFF
    return values


# ---- (b) transcription of the engine --------------------------------------------------------------------
class Engine:
    """engines/darkseed2/variables.cpp: values are uint8, unknown names are created on set and read as 0."""

    def __init__(self, values):
        self.v = {n: val & 0xFF for n, val in zip(NAMES, values)}

    def get(self, name):
        return self.v.get(name, 0)

    def set(self, name, val):
        self.v[name] = val & 0xFF

    def cond_part(self, p):
        if p[0] == "*":
            return self.get(p[1:]) == 23
        if p[0] == "+":
            return self.get(p[1:]) == 24
        if p[0] == "@":
            return self.get(p[1:]) == 25
        if p[0] == "!":
            return self.get(p[1:]) == 0
        if p[0] == "=":
            n, val = p[1:].split(",")
            return self.get(n) == int(val or 0)
        return self.get(p) != 0

    def cond(self, text):
        r = True
        for p in text.split(" "):
            if p:
                r = r and self.cond_part(p)
        return r

    def change(self, text):
        for p in text.split(" "):
            if not p:
                continue
            if p[0] == "*":
                self.set(p[1:], 23)
            elif p[0] == "+":
                self.set(p[1:], 24)
            elif p[0] == "@":
                self.set(p[1:], 25)
            elif p[0] == "!":
                self.set(p[1:], 0)
            elif p[0] == "=":
                n, val = p[1:].split(",")
                self.set(n, int(val or 0))
            else:
                self.set(p, 1)

    def values(self):
        return [self.v[n] for n in NAMES]


def cases():
    """Single terms, then two- and three-term lists, over initial values."""
    prefixes = ["", "!", "*", "+", "-", "^", "@", "/"]
    out = [("%sALPHA" % p) for p in prefixes] + ["=ALPHA,%d" % c for c in CONST]
    out += ["NOSUCH", "!NOSUCH", "+NOSUCH", "=NOSUCH,3"]
    out += ["ALPHA BETA", "!ALPHA BETA", "+ALPHA @BETA", "*ALPHA ^BETA -GAMMA", "/ALPHA /BETA", "=ALPHA,2 BETA", ""]
    out.append(" ".join(["ALPHA"] * 11))     # eleven terms: the original cuts at ten
    # runs of separators, and a "=NAME,n" term together with them or with commas
    out += ["ALPHA      !BETA", "*ALPHA       !BETA =GAMMA,0", "=ALPHA,1      BETA", "ALPHA, BETA =GAMMA,2", "=ALPHA, 3 BETA"]
    return out


def run(mutants=False):
    orig = Original()
    cnt = dict(cases=0, parse_bad=0, test_bad=0, apply_bad=0, eng_test_diff={}, eng_apply_diff={})
    for text in cases():
        n, words = orig.parse(text)
        cn, cw = contract_parse(text)
        if (n, words) != (cn, cw):
            cnt["parse_bad"] += 1
            print("PARSE differs for %r: original %s %s, contract model %s %s" % (text, n, words[:3], cn, cw[:3]))
        for a in VALUES:
            vals = [0] * len(NAMES)
            for j in (21, 22, 23, 24):
                vals[j] = a if j == 21 else (a + j) & 0xFFFF
            orig.set_values(vals)
            t = orig.test(words)
            cnt["cases"] += 1
            if t != contract_test(words, vals):
                cnt["test_bad"] += 1
            orig.set_values(vals)
            orig.apply(words)
            after = orig.get_values()
            if after != contract_apply(words, vals):
                cnt["apply_bad"] += 1
            if a <= 0xFF:       # engine values are bytes
                eng = Engine(vals)
                key = text.split(" ")[0][:1] if text else "(empty)"
                if bool(t) != eng.cond(text):
                    cnt["eng_test_diff"].setdefault(key, []).append((text, a))
                eng.change(text)
                if [x & 0xFFFF for x in after[:25]] != eng.values():
                    cnt["eng_apply_diff"].setdefault(key, []).append((text, a))
    return cnt


def main():
    if "--mutants" in sys.argv:
        global VARIANT
        for v in ("swap *,+", "<= as <", "no wrap"):
            VARIANT = v
            c = run()
            print("wrong contract model %-10s %s" % (v, "caught" if (c["parse_bad"] or c["test_bad"] or c["apply_bad"]) else "NOT CAUGHT"))
        return
    c = run()
    print("cases (term text x initial value): %d; parse differs from contract model: %d; test differs: %d; apply differs: %d"
          % (c["cases"], c["parse_bad"], c["test_bad"], c["apply_bad"]))
    print("engine transcription vs original, differing (term text, initial value) cases by first character of the text:")
    for kind in ("eng_test_diff", "eng_apply_diff"):
        print(" ", "conditions" if kind == "eng_test_diff" else "changes")
        for key, lst in sorted(c[kind].items()):
            print("    %-8s %3d cases, e.g. %r" % (key, len(lst), lst[0]))


if __name__ == "__main__":
    main()
