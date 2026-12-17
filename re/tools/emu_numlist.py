#!/usr/bin/env python3
"""Number lists with the V(n) repeat and V(n d) ramp forms: the original routine 1060:0d2e run in Unicorn, compared with
(a) a model written from its contract and (b) a Python transcription of the engine's RoomConfigSprite::parsePackedIntLine
(engines/darkseed2/roomconfig.cpp, transcribed by hand, not the compiled C++).

(a) must equal the original on every case, and the wrong variants of it must fail (--mutants).
(b) is expected to differ: findings go to PORT_WORKLIST row P044.

Inputs: synthetic cases plus every distinct real Sequence=/PosX=/PosY=/ScaleVal= argument string of the data
(made by numlist_lines.py; pass its json as the first argument, optional).
Run from re/tools with re/.venv/bin/python.
"""
import json
import sys

import win16_stubs
from ne_unicorn import Machine, SCRATCH_SEL

TEXT_OFF = 0x8000
OUT_OFF = 0x2000
COUNT = 128


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


class Original:
    def __init__(self):
        self.m = Machine()
        win16_stubs.install(self.m)
        assert self.m.read(self.m.dgroup, TEXT_OFF, 512) == bytes(512)

    def parse(self, text, count=COUNT):
        m = self.m
        m.write(m.dgroup, TEXT_OFF, text.encode("latin1") + bytes(256 - len(text)))
        m.write(SCRATCH_SEL, OUT_OFF, b"\x00" * 1024)
        # cdecl far: text near at bp+6, output far at bp+8/bp+a, count at bp+c
        n, _ = m.call_far(0x1060, 0x0D2E, [(count, 2), (SCRATCH_SEL, 2), (OUT_OFF, 2), (TEXT_OFF, 2)])
        n = s16(n)
        vals = [s16(int.from_bytes(m.read(SCRATCH_SEL, OUT_OFF + 2 * i, 2), "little")) for i in range(max(count, n))]
        return n, vals


VARIANT = None


def contract_parse(text, count=COUNT):
    """Model of the original's flow (zero bytes follow the text). Separators: space , CR LF. V(n) repeats, V(n d) ramps.
    The terminator of every number is consumed, so the scan can run past the end of the text; a repeat or ramp is not cut at count."""
    t = text.encode("latin1") + b"\0" * 64
    ch = lambda i: chr(t[i]) if i < len(t) else "\0"
    out, p = [], 0
    while len(out) < count:
        if ch(p) == "\0":
            break
        while ch(p) in " ,\r\n":
            p += 1
        if ch(p) == "\0":
            break
        sign = 1
        if ch(p) == "-":
            sign, p = -1, p + 1
            if VARIANT == "no negative":
                sign = 1
        v = 0
        while True:
            c = ch(p)
            p += 1
            if not c.isdigit():
                break
            v = v * 10 + int(c)
        if ch(p - 1) == "(":
            n = 0
            while True:
                c = ch(p)
                p += 1
                if not c.isdigit():
                    break
                n = n * 10 + int(c)
            if ch(p - 1) == ")":
                if n > 0:
                    out += [sign * v] * n
            else:
                base, step = sign * v, 1
                if ch(p) == "-":
                    step, p = -1, p + 1
                    if VARIANT == "ramp ignores sign":
                        step = 1
                d = 0
                while True:
                    c = ch(p)
                    p += 1
                    if not c.isdigit():
                        break
                    d = d * 10 + int(c)
                if ch(p - 1) == ")" and n > 0:
                    out += [base + k * step * d for k in range(n)]
        else:
            out.append(sign * v)
    n = len(out)
    return n, [s16(x) for x in out] + [0] * max(0, count - n)


def engine_parse(args):
    """Transcription of RoomConfigSprite::parsePackedIntLine (atoi - 1 on every value)."""
    def atoi(s):
        i = 0
        while i < len(s) and s[i] in " \t":
            i += 1
        j = i
        if j < len(s) and s[j] in "+-":
            j += 1
        while j < len(s) and s[j].isdigit():
            j += 1
        try:
            return int(s[i:j])
        except ValueError:
            return 0
    ints = []
    if not args:
        return True, ints
    sq, i = "", 0
    while i < len(args):
        if args[i] == " ":
            sq += " "
            while i < len(args) and args[i] == " ":
                i += 1
        elif args[i] == "(":
            sq += "("
            i += 1
            while i < len(args) and args[i] == " ":
                i += 1
        else:
            sq += args[i]
            i += 1
    s = sq
    while s:
        sp, op, cp = s.find(" "), s.find("("), s.find(")")
        if (sp >= 0 and op < 0) or (sp >= 0 and sp < op) or (sp < 0 and op < 0):
            ints.append(atoi(s) - 1)
            if sp < 0:
                return True, ints
            s = s[sp + 1:]
            continue
        if op < 0 or cp < 0:
            return False, ints
        start = atoi(s) - 1
        count = atoi(s[op + 1:])
        inc = atoi(s[sp + 1:]) if (sp >= 0 and op < sp < cp) else 0
        for _ in range(count):
            ints.append(start)
            start += inc
        s = s[cp + 1:].lstrip(" ")
    return True, ints


def synthetic():
    return ["", "7", "1 2 3", "0(9 0)", "0(9 0) 420(28 -2) 364(24 -1)", "128(4) 110(4) 96(4) 96", "414(11 -4)", "5(0)", "5(-3)",
            "1(3", "1(3 1", "-5", "-5(2)", "-5(3 2)", "3,4,5", "3, 4", "1 2 3 4 5 6 7 8 9 10 11 12", "10(200)", "100(100 1)", "1 ( 2 )", "1(2 3)  4",
            "1(2 -1)", "255(2 0)", "70000", "-1"]


def run(lines):
    orig = Original()
    stats = dict(n=0, model_bad=0, eng_same=0, eng_shift=0, eng_other=0)
    other = []
    for text in lines:
        stats["n"] += 1
        on, ov = orig.parse(text)
        mn, mv = contract_parse(text)
        if (on, ov) != (mn, mv):
            stats["model_bad"] += 1
            if stats["model_bad"] <= 5:
                print("MODEL differs for %r: original %s %s, model %s %s" % (text, on, ov[:6], mn, mv[:6]))
        ok, ev = engine_parse(text)
        o_list = ov[:on]
        if not ok:
            stats["eng_other"] += 1
            other.append((text, "engine fails", o_list[:4]))
        elif ev == o_list:
            stats["eng_same"] += 1
        elif [s16(x + 1) for x in ev] == o_list:
            stats["eng_shift"] += 1
        else:
            stats["eng_other"] += 1
            other.append((text, ev[:6], o_list[:6]))
    return stats, other


def main():
    lines = synthetic()
    keyed = {}
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        keyed = json.load(open(sys.argv[1]))
        for k, v in keyed.items():
            lines += v
    if "--mutants" in sys.argv:
        global VARIANT
        for v in ("no negative", "ramp ignores sign"):
            VARIANT = v
            st, _ = run(lines)
            print("wrong contract model %-12s %s" % (v, "caught" if st["model_bad"] else "NOT CAUGHT"))
        return
    st, other = run(lines)
    print("argument strings: %d (synthetic %d, real %d); contract model differs from original: %d"
          % (st["n"], len(synthetic()), st["n"] - len(synthetic()), st["model_bad"]))
    print("engine transcription vs original: equal %d, every value one lower (the -1) %d, other %d"
          % (st["eng_same"], st["eng_shift"], st["eng_other"]))
    for o in other[:15]:
        print("  other:", o)


if __name__ == "__main__":
    main()
