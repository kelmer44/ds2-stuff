#!/usr/bin/env python3
"""Compare a DS2SGnn.SAV made by the original with the headless original's state after a scripted run.

Usage: save_compare.py SAVE [--ticks N] --click TICK:X:Y ... --choose N ...   (the arguments of headless.py)
Layout: contracts/1018_09ce.md; scramble: contracts/1018_05c0.md.
"""
import struct
import sys

import headless


def load_save(path):
    data = bytearray(open(path, "rb").read())
    key = 0x4E16A83F
    for i in range(0, len(data) // 4 * 4, 4):
        key = (key + (key >> 7)) & 0xFFFFFFFF
        data[i:i + 4] = struct.pack("<I", struct.unpack_from("<I", data, i)[0] ^ key)
    words = list(struct.unpack("<%dh" % (len(data) // 2), data[:len(data) // 2 * 2]))
    assert words[10] & 0xFFFF == 0xFADA and words[-1] & 0xFFFF == 0xFADA, "not a save of this version"
    return words


def main():
    saved = load_save(sys.argv[1])
    sys.argv = [sys.argv[0]] + sys.argv[2:]
    m = headless.main()

    def word(sel, off):
        return struct.unpack("<h", m.read(sel, off, 2))[0]

    def name(i):
        return m.read(0x10E0, 0x5F0 + 25 * i, 25).split(b"\0")[0].decode("latin1")

    bad, rolled = [], []      # rolled: random numbers, which depend on the timing of the run
    state = m.state()
    for key, i in (("mode", 0), ("mike_x", 1), ("mike_y", 2), ("facing", 3), ("cursor", 8), ("speed", 9)):
        if state[key] != saved[i]:
            bad.append("%s: save %d, run %d" % (key, saved[i], state[key]))
    count = state["variables"]
    for i, v in enumerate(saved[11:11 + count]):
        if v != word(m.dgroup, 0x5E14 + 2 * i):
            line = "variable %d %s: save %d, run %d" % (i, name(i), v, word(m.dgroup, 0x5E14 + 2 * i))
            (rolled if name(i).startswith("SysRandom") else bad).append(line)
    pos = 11 + count + 50
    for i, there in enumerate(saved[11 + count:pos]):
        off, sel = struct.unpack("<HH", m.read(m.dgroup, 0x6116 + 4 * i, 4))
        if bool(there) != bool(sel or off):
            bad.append("conversation %d record: save %s, run %s" % (i, bool(there), bool(sel or off)))
        if there:
            n = saved[pos] + 1
            theirs, pos = saved[pos:pos + n], pos + n
            ours = [word(sel, off + 2 * k) for k in range(n)] if sel else []
            if theirs != ours:
                bad.append("conversation %d record: save %s, run %s" % (i, theirs, ours))
    for line in rolled:
        print("random, not counted: " + line)
    print("\n".join(bad) or "MATCH: header, %d variables (random ones aside) and the conversation records" % count)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
