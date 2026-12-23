#!/usr/bin/env python3
"""Saves that put both games where the cases of re/ORIGINAL_BUGS.md can be seen.

The headless original plays the opening talk, sets the variables of each case, enters the room with the game's own
routines and writes the slot with the game's own save routine (1018:09ce). Each slot is then loaded again (1018:0648)
and compared. Nothing is written outside captures/headless; install the files by hand.

Usage (from re/): .venv/bin/python tools/bug_saves.py SLOT   (one slot per run: a fresh game each time)
"""
import functools
import struct
import sys

import headless as H

# (slot, title, room, room we come from, variables). Room None: stay in Mike's bedroom after the opening talk.
CASES = [
    (2, "1 armario", None, 0, {"PandoraToldFortune": 1, "MikeClosetUsed": 1}),
    (3, "2 criatura", 805, 804, {"Location0805": 1, "InDarkWorld": 1, "HaveMagnet": 1, "HaveCrossBow": 1}),
    (4, "3 feriante", 307, 308, {"Location0307": 1}),
    (5, "4 cama", 601, 602, {"Location0601": 1, "InDarkWorld": 1}),
    (6, "5a juzgado", 401, 402, {"Location0401": 1, "TalkKeeperScrolls": 1}),
    (7, "5b morgue", 403, 404, {}),
    (8, "5c payaso", 301, 303, {"Location0301": 1, "HypnosisOne": 1}),
    (9, "6 mama", 102, 101, {"Location0102": 1, "TalkedMom": 1, "Location0604": 1}),
]


# With --try, the clicks of each case are made after saving, and the texts, sounds and choices they lead to are printed
TRY = {
    2: [("use", 500, 200), ("use", 444, 200), ("use", 500, 200)],
    4: [("use", 195, 200)],
    5: [("go", 180, 330), ("go", 340, 380)],
    6: [("look", 360, 240), ("look", 360, 240), ("look", 535, 315)],
    7: [("look", 215, 200), ("look", 215, 200)],
    8: [("look", 165, 250), ("look", 165, 250)],
    9: [("use", 355, 210), ("use", 355, 210)],
}
CHOOSE = {4: [0, 0, 0, 0, 0, 0], 9: [0, 1, 0]}


def main():
    m = H.Headless(ticks=400000)
    m.clicks = [(40, 315, 225)]
    m.choices = [0, 2, 1, 0, 0, 0, 1, 0, 1]
    word = lambda off: struct.unpack("<H", m.read(m.dgroup, off, 2))[0]
    trying = "--try" in sys.argv
    jobs = [case for case in CASES if case[0] == int(sys.argv[1])]
    sys.argv = sys.argv[:1]
    made = {}
    state = {"job": None, "base": None, "quiet": 0, "since": 0}

    def setvar(name, value):
        m.write(m.dgroup, 0x5E14 + 2 * list(m.variables()).index(name), struct.pack("<h", value))

    def snapshot():
        return {"room": word(0x007C), "x": word(0x3CAE), "y": word(0x3CB0), "facing": word(0x8E3C), "vars": m.variables()}

    def enter(room, frm):
        hwnd = next(iter(m.windows))
        m.write(m.dgroup, 0x0044, b"\0\0")
        m.write(m.dgroup, 0x036E, b"\1\0")
        m.callback((0x1048, 0x21B0), [(word(0x6894), 2), (word(0x6892), 2)])
        m.callback((0x1050, 0x035A), [(word(0x5CC0), 2), (word(0x5CBE), 2)])
        m.queue.clear()
        m.callback((0x1048, 0x3236), [(room, 2), (hwnd, 2)])
        m.write(m.dgroup, 0x0044, b"\1\0")
        m.write(m.dgroup, 0x036E, b"\0\0")

    def tick():
        still = not m.busy() and word(0x007C) >= 100
        state["quiet"] = state["quiet"] + 1 if still else 0
        state["since"] += 1
        if state["job"] is None:
            if state["quiet"] < 36:
                return
        else:
            if state["quiet"] < 36 and state["since"] < 3000:
                return
            slot, title, room, frm, values = state["job"]
            for name, value in values.items():
                setvar(name, value)
            made[slot] = snapshot()
            m.callback((0x1018, 0x09CE), [(slot, 2)])
            print("slot %d %-11s room %d mike %d,%d%s" % (slot, title, made[slot]["room"], made[slot]["x"], made[slot]["y"],
                                                          "" if still else "  (NOT still)"), flush=True)
            if trying:
                state["mark"] = len(m.log)
                m.script = list(TRY.get(slot, []))
                m.choices = list(CHOOSE.get(slot, []))
                m.quiet = [None, 0]
                m.scripted_tick = functools.partial(H.Headless.scripted_tick, m)
                return
        if state["base"] is None:
            state["base"] = m.variables()
        if not jobs:
            raise H.Stop("jobs done")
        state["job"] = slot, title, room, frm, values = jobs.pop(0)
        state.update(quiet=0, since=0)
        for i, value in enumerate(state["base"].values()):      # every case starts from the same variables
            m.write(m.dgroup, 0x5E14 + 2 * i, struct.pack("<h", value))
        for name, value in values.items():
            setvar(name, value)
        if room is not None:
            setvar("FromRoom", frm)
            enter(room, frm)

    m.scripted_tick = tick
    try:
        m.start()
    except H.Stop as stop:
        print("end:", stop)
    except BaseException as error:
        print("end:", type(error).__name__, str(error)[:200], "in job", state["job"])

    if trying:
        last = None
        for _, kind, text in m.log[state.get("mark", 0):]:
            if kind in ("input", "choice", "dialog", "sound", "video", "text") or ".wav" in text.lower():
                if text != last and not text.startswith("right click"):
                    print("  ", kind, text[:150])
                last = text
        m.screenshot(H.OUT + "/try%s.png" % "".join(str(s) for s in made))
        return

    # Load each slot with the game's own routine and compare
    hwnd = next(iter(m.windows))
    for slot, was in sorted(made.items()):
        try:
            m.callback((0x1018, 0x0648), [(slot, 2), (hwnd, 2)])
        except BaseException as error:
            print("slot %d load: %s %s" % (slot, type(error).__name__, str(error)[:200]))
            continue
        now = snapshot()
        differ = [k for k in ("room", "x", "y", "facing") if now[k] != was[k]]
        differ += [n for n, v in was["vars"].items() if now["vars"][n] != v and not n.startswith("SysRandom")]
        print("slot %d loads back: %s" % (slot, "same" if not differ else "differs in " + ", ".join(differ)))


if __name__ == "__main__":
    main()
