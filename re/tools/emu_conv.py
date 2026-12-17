#!/usr/bin/env python3
"""Run the original's conversation loader and dialog for two checks (worklist P030 and P058).

The game is first booted headless through the opening talk (the route of the calibration save), then its own routines
are called: load a conversation (1068:2a72), run its dialog (1068:15b8), store its flags and free it (1068:2d64).

P030: load CONV0032 and list the reply names of each entry of interest (entry `tell` has a line starting with '.').
P058: talk to Mom twice, with TalkedMom and TelevisionUsed set, and compare the lines offered.

Run from re/ with .venv/bin/python tools/emu_conv.py. Uses headless.py as it is (Windows is our stand-in).
"""
import struct
import sys

import headless

ROUTE = "--ticks 14000 --click 40:315:225 " + " ".join("--choose %d" % c for c in (0, 2, 1, 0, 0, 0, 1, 0, 1))


def main():
    sys.argv = [sys.argv[0]] + ROUTE.split()
    m = headless.main()
    m.max_ticks = 10 ** 9
    hwnd = next(iter(m.windows))

    def cstr(sel, off):
        return m.read(sel, off, 40).split(b"\0")[0].decode("latin1")

    def far(sel, off):
        o, s = struct.unpack("<HH", m.read(sel, off, 4))
        return s, o

    def load(name):
        block = m.global_alloc(32)
        m.write(block, 0, name.encode() + b"\0")
        m.callback((0x1000 + 8 * 13, 0x2a72), [(block, 2), (0, 2)])

    def unload():
        sel, off = far(m.dgroup, 0x5cba)
        m.callback((0x1000 + 8 * 13, 0x2d64), [(sel, 2), (off, 2)])

    def messages(entry_name):
        """Reply names of every entry called entry_name, in list order."""
        found = []
        csel, coff = far(m.dgroup, 0x5cba)
        nsel, noff = far(csel, coff + 0x216)
        while nsel:
            esel, eoff = far(nsel, noff)
            while esel:
                if cstr(esel, eoff + 0x2b).lower() == entry_name:
                    replies = []
                    msel, mof = far(esel, eoff + 0x11)
                    while msel:
                        replies.append(cstr(msel, mof + 6))
                        msel, mof = far(msel, mof + 0x13)
                    found.append(replies)
                esel, eoff = far(esel, eoff + 0x3f)
            nsel, noff = far(nsel, noff + 0x3a)
        return found

    print("\nP030: CONV0032")
    load("CONV0032")
    for name in ("tell", "who", "curious"):
        print("  entry %-8s replies %s" % (name, messages(name)))
    unload()

    print("\nP058: Mom (CONV0002)")
    names = list(m.variables())
    for var in ("TalkedMom", "TelevisionUsed"):
        i = [n.lower() for n in names].index(var.lower())
        m.write(m.dgroup, 0x5e14 + 2 * i, struct.pack("<h", 1))

    def talk(picks):
        """Run the dialog taking `picks`; print every list offered."""
        seen = len(m.log)
        m.choices = list(picks)
        load("CONV0002")
        try:
            m.callback((0x1000 + 8 * 13, 0x15b8), [(hwnd, 2)])
        finally:
            for _, kind, text in m.log[seen:]:
                if kind == "choice":
                    print("   ", text)

    print("  first talk: 'Hola, Mama', then the second line of the next list")
    talk([0, 1])
    unload()
    print("  second talk: 'Hola, Mama', then look at the list")
    try:
        talk([0])
    except headless.Stop as stop:
        print("    (stopped with the list open)" if "waiting" in str(stop) else "    STOP %s" % stop)


if __name__ == "__main__":
    main()
