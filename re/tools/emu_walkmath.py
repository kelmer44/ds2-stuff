#!/usr/bin/env python3
"""The player's step math: atan2 (10a0:00be), sine (10a0:0000), cosine (10a0:005e) and fixmul14 (10a0:0080) run in Unicorn,
compared with a transcription (the one the engine port follows) and with the tables the transcription is built from.

Not engine code. Run from re/tools with re/.venv/bin/python: emu_walkmath.py
"""
import math
import random
import struct
import sys

import win16_stubs
from ne_unicorn import Machine

m = Machine()
win16_stubs.install(m)


def u16(v):
    return v & 0xFFFF


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def orig_atan2(a, b):
    return m.call_far(0x10a0, 0x00be, [(u16(b), 2), (u16(a), 2)])[0] & 0xFFFF


def orig_sin(angle):
    return s16(m.call_far(0x10a0, 0x0000, [(u16(angle), 2)])[0])


def orig_cos(angle):
    return s16(m.call_far(0x10a0, 0x005e, [(u16(angle), 2)])[0])


def orig_fixmul14(a, b):
    return s16(m.call_far(0x10a0, 0x0080, [(u16(b), 2), (u16(a), 2)])[0])


# The tables in the data segment
ATAN = list(m.read(m.dgroup, 0x266c, 257))
SIN = list(struct.unpack("<257h", m.read(m.dgroup, 0x246a, 514)))

# What the C++ port can compute instead of embedding the tables
ATAN_FORMULA = [round(math.atan(i / 256) * 512 / math.pi) for i in range(257)]
SIN_FORMULA = [round(16384 * math.sin(i * (math.pi / 2) / 256)) for i in range(257)]


def model_atan2(a, b):
    flags = 0
    if a < 0:
        flags = 4
        a = -a
    if b < 0:
        flags |= 2
        b = -b
    if a == b:
        if a == 0:
            return 0xFFFF
        base = 0x80
    else:
        if b < a:
            a, b = b, a
            flags |= 1
        q = (a << 16) // b                      # a is the smaller one, b the larger
        index = q >> 8
        if (q & 0xFF) > 0x80:
            index += 1
        base = ATAN[index]
    if flags == 1:
        v = 0x100 - base
    elif flags == 2:
        v = 0x200 - base
    elif flags == 3:
        v = 0x100 + base
    elif flags == 4:
        v = -base
    elif flags == 5:
        v = base - 0x100
    elif flags == 6:
        v = base - 0x200
    elif flags == 7:
        v = -(0x100 + base)
    else:
        v = base
    if v < 0:
        v += (0x3FF - v) & 0xFC00
    if v > 0x400:
        v -= (v - 1) & 0xFC00
    return v


def model_sin(angle):
    quadrant = (angle >> 8) & 3
    i = angle & 0xFF
    if quadrant == 0:
        return SIN[i]
    if quadrant == 1:
        return SIN[256 - i]
    if quadrant == 2:
        return -SIN[i]
    return -SIN[256 - i]


def model_cos(angle):
    return model_sin(angle + 256)


def model_fixmul14(a, b):
    return s16((a * b) >> 14)


def model_step(dx, dy, step):
    """One walking step toward a point dx, dy away: the displacement the original adds to the position."""
    angle = model_atan2(dy, dx)
    mx = model_fixmul14(model_cos(angle), step << 2) >> 2
    my = model_fixmul14(model_sin(angle), step << 2) >> 2
    return mx, my


def orig_step(dx, dy, step):
    angle = orig_atan2(dy, dx)
    mx = orig_fixmul14(orig_cos(angle), step << 2) >> 2
    my = orig_fixmul14(orig_sin(angle), step << 2) >> 2
    return mx, my


def main():
    bad = 0
    print("atan table equals the formula:", ATAN == ATAN_FORMULA, "(first difference at %s)" % next(
        (i for i in range(257) if ATAN[i] != ATAN_FORMULA[i]), None))
    print("sine table equals the formula:", SIN == SIN_FORMULA, "(first difference at %s)" % next(
        (i for i in range(257) if SIN[i] != SIN_FORMULA[i]), None))

    for angle in range(1024):
        if orig_sin(angle) != model_sin(angle) or orig_cos(angle) != model_cos(angle):
            bad += 1
            print("sin/cos differ at", angle)
    print("sine and cosine: 1024 angles checked")

    n = 0
    for a in range(-45, 46):
        for b in range(-45, 46):
            n += 1
            if orig_atan2(a, b) != model_atan2(a, b):
                bad += 1
                if bad < 10:
                    print("atan2 differs for", a, b, orig_atan2(a, b), model_atan2(a, b))
    rnd = random.Random(1)
    for _ in range(3000):
        a, b = rnd.randint(-640, 640), rnd.randint(-480, 480)
        n += 1
        if orig_atan2(a, b) != model_atan2(a, b):
            bad += 1
            if bad < 10:
                print("atan2 differs for", a, b, orig_atan2(a, b), model_atan2(a, b))
    print("atan2: %d inputs checked" % n)

    n = 0
    for _ in range(3000):
        dx, dy, step = rnd.randint(-640, 640), rnd.randint(-480, 480), rnd.randint(6, 14)
        n += 1
        if orig_step(dx, dy, step) != model_step(dx, dy, step):
            bad += 1
            if bad < 10:
                print("step differs for", dx, dy, step, orig_step(dx, dy, step), model_step(dx, dy, step))
    print("whole step: %d inputs checked" % n)
    print("RESULT: %d differences" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
