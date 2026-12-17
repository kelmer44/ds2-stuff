#!/usr/bin/env python3
"""Headless original: after the opening talk, change rooms with the game's own routines (as 1058:0be2 does) and print
where Mike is and the objects' disabled words. Used for P054 and P059.

Usage (from re/): .venv/bin/python tools/enter_rooms.py p059 | ROOM ...
"""
import json
import struct
import sys

from unicorn import UC_HOOK_CODE

import headless as H
import ne_unicorn as N

seg = lambda s: N.SEG_LIN0 + ((s-0x1000)//8)*N.SEG_STRIDE

def run(jobs, ticks=200000):
    m=H.Headless(ticks=ticks); m.clicks=[(40,315,225)]; m.choices=[0,2,1,0,0,0,1,0,1]
    w=lambda off: struct.unpack("<H", m.read(m.dgroup, off, 2))[0]
    def setvar(name, v):
        i = list(m.variables()).index(name) if name else 0
        m.write(m.dgroup, 0x5e14+2*i, struct.pack("<h", v))
    state = {"job": None, "since": 0, "quiet": 0, "patch": None}
    def on_entry(uc, addr, size, u):
        if state["patch"] is None: return
        off, sel = w(0x6892), w(0x6894)
        o, s = struct.unpack("<HH", m.read(sel, off+2, 4))
        while s:
            if struct.unpack("<h", m.read(s, o+0x0e, 2))[0] == state["patch"][0]:
                m.write(s, o+0x12, struct.pack("<h", state["patch"][1]))
            o, s = struct.unpack("<HH", m.read(s, o+0x91, 4))
    m.uc.hook_add(UC_HOOK_CODE, on_entry, begin=seg(0x1048)+0x24ee, end=seg(0x1048)+0x24ee)
    def tick():
        state["quiet"] = state["quiet"]+1 if not m.busy() and w(0x007c) >= 100 else 0
        if state["job"] is None:
            if state["quiet"] < 36: return
        else:
            state["since"] += 1
            if state["since"] < 12: return
            room, frm, patch = state["job"]
            objs = m.objects()
            print("room %4d from %4s flag %-4s -> mike %d,%d objects %d disabled %s" % (room, frm, patch and patch[1],
                  *struct.unpack("<hh", m.read(m.dgroup, 0x3cae, 4)), len(objs), sorted({o["disabled"] for o in objs}) or "-"), flush=True)
        if not jobs: raise H.Stop("jobs done")
        state["job"] = room, frm, patch = jobs.pop(0)
        state.update(since=0, patch=patch)
        setvar("FromRoom", frm)
        hwnd = next(iter(m.windows))
        m.write(m.dgroup, 0x0044, b"\0\0"); m.write(m.dgroup, 0x036e, b"\1\0")
        m.callback((0x1000+8*((0x1048-0x1000)//8), 0x21b0), [(w(0x6894),2),(w(0x6892),2)])
        m.callback((0x1050, 0x035a), [(w(0x5cc0),2),(w(0x5cbe),2)])
        m.queue.clear()
        m.callback((0x1048, 0x3236), [(room,2),(hwnd,2)])
        m.write(m.dgroup, 0x0044, b"\1\0"); m.write(m.dgroup, 0x036e, b"\0\0")
        state["patch"] = None
    m.scripted_tick = tick
    try: m.start()
    except BaseException as e: print("end:", type(e).__name__, str(e)[:200], "in job", state["job"])

if __name__ == "__main__":
    if sys.argv[1:] == ["p059"]:    # (room, FromRoom, (From room of the entry line to patch, fifth number) or None)
        run([(101, 102, (102, 0)), (101, 102, (102, 1)), (315, 812, None), (812, 315, None), (812, 811, None)])
    else:
        run([(int(r), 0, None) for r in sys.argv[1:]])
