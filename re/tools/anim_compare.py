#!/usr/bin/env python3
"""Compare how room animations cycle in the original and in the engine: the order of pictures in a screen region over time.

Usage (from re/): .venv/bin/python tools/anim_compare.py [--orig-cache BASE]   (the kitchen: the steam over the pot, Mom's arm, the bird)
`--orig-cache BASE` keeps the original's patterns in BASE_<room>.json (written when missing, read when present).
A snapshot compare cannot tell animations apart when the two sides are at different phases of a loop. This watches a
region for a while on both sides (the engine through the driver's `watch` command, the original through the headless
emulator), gives each distinct picture a letter in the order it appears, and checks that the engine's letter sequence is the
original's cycle from some starting point (rotation), with the same letters for the same pictures. Random pauses (a sprite's
random window) make the time between changes differ, so only the order is compared, not the times.
Exit status 0 if every region follows the same cycle, 1 if not, 2 if a side failed.
"""
import contextlib
import io
import hashlib
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))

# Room, the room it is entered from, and the regions to watch. The first region of a room changes at every step: it is the unit of the others.
JOBS = [(102, 101, 40000, {"steam over the pot": (436, 150, 456, 176), "Mom's arm": (404, 172, 420, 190), "the bird": (272, 152, 288, 168)}),
        (201, 108, 200000, {"the traffic light": (136, 20, 152, 70), "the blinking sign": (584, 232, 624, 272)})]
RANDOM_PAUSES = ("the bird", "the blinking sign", "the traffic light")      # animations that wait for random numbers: only the order counts
ROOM, FROM, SPAN, REGIONS = JOBS[0]    # SPAN: milliseconds watched, for each region on the engine side and all together on the original's


def engine_patterns():
    talk = [l.strip() for l in open(os.path.join(RE, "harness", "sessions", "room101.txt")) if l.startswith("choose")]
    script = ["title", "click 315 225"] + talk + ["idle", "still", "room %d %d" % (ROOM, FROM)]
    for x0, y0, x1, y1 in REGIONS.values():
        script.append("watch %d %d %d %d %d" % (x0, y0, x1, y1, SPAN))
    script.append("quit")
    path = os.path.join(OUT, "anim_compare.txt")
    with open(path, "w") as f:
        f.write("\n".join(script) + "\n")
    if subprocess.run([os.path.join(RE, "harness", "run.sh"), path], env=dict(os.environ, DS2_LIMIT=str(3000 + SPAN // 1000 * len(REGIONS)))).returncode:
        return None
    seqs = [[(c[0], c[1]) for c in json.loads(l)["changes"]] for l in open(os.path.join(OUT, "run", "state.jsonl")) if '"watch"' in l]
    return seqs if len(seqs) == len(REGIONS) else None


def original_patterns():
    import headless
    H = headless.Headless
    st = {"t0": None, "last": {k: None for k in REGIONS}, "log": {k: [] for k in REGIONS}}
    orig = H.scripted_tick

    def tick(self):
        try:
            r = orig(self)
        except headless.Stop as e:
            if "script finished" not in str(e):
                raise
            if st["t0"] is None:
                st["t0"] = self.clock
            r = None
        if st["t0"] is not None:
            if self.clock - st["t0"] > SPAN:
                raise headless.Stop("watched")
            for name, (x0, y0, x1, y1) in REGIONS.items():
                region = b"".join(bytes(self.frame[y * 640 + x0:y * 640 + x1]) for y in range(y0, y1))
                h = hashlib.md5(region).hexdigest()[:8]
                if h != st["last"][name]:
                    st["last"][name] = h
                    st["log"][name].append((self.clock, h))
        return r
    H.scripted_tick = tick
    try:
        args = ["x", "--ticks", str(14000 + SPAN // 50), "--click", "40:315:225"]
        for c in "0 2 1 0 0 0 1 0 1".split():
            args += ["--choose", c]
        args += ["--do", "room:%d:%d" % (ROOM, FROM)]
        old, sys.argv = sys.argv, args
        with contextlib.redirect_stdout(io.StringIO()):
            headless.main()
        sys.argv = old
    finally:
        H.scripted_tick = orig
    return [st["log"][k] for k in REGIONS]


def letters(seq):
    names = {}
    return "".join(names.setdefault(h, chr(65 + len(names))) for t, h in seq)


def usual_gap(seq):
    """The most common time between two changes, in milliseconds."""
    gaps = [seq[i + 1][0] - seq[i][0] for i in range(len(seq) - 1)]
    return max(set(gaps), key=gaps.count) if gaps else 0


def cycle(pattern):
    """The shortest repeating part of the pattern (it has to repeat at least twice)."""
    for k in range(1, len(pattern) // 2 + 1):
        if all(pattern[i] == pattern[i + k] for i in range(len(pattern) - k)):
            return pattern[:k]
    return None


def follows(cyc, pattern):
    """Is the pattern the cycle from some starting point, the same picture always having the same letter?"""
    k = len(cyc)
    for rot in range(k):
        mapping, back = {}, {}
        ok = True
        for i, ch in enumerate(pattern):
            want = cyc[(i + rot) % k]
            if mapping.setdefault(ch, want) != want or back.setdefault(want, ch) != ch:
                ok = False
                break
        if ok:
            return True
    return False


def main():
    global ROOM, FROM, SPAN, REGIONS
    status = 0
    for ROOM, FROM, SPAN, REGIONS in JOBS:
        print("room %d" % ROOM)
        status = max(status, one_room())
    return status


def one_room():
    eng = engine_patterns()
    if eng is None:
        print("INCOMPLETE: the engine run failed")
        return 2
    base = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    path = "%s_%d.json" % (base, ROOM) if base else None
    if path and os.path.exists(path):
        orig = json.load(open(path))
    else:
        orig = original_patterns()
        if path:
            json.dump(orig, open(path, "w"))
    status = 0
    # The first region changes at every step of the room: its change interval is the unit of the others
    unit_e, unit_o = usual_gap(eng[0]), usual_gap(orig[0])
    for (name, _), e, o in zip(REGIONS.items(), eng, orig):
        pe, po = letters(e), letters(o)
        cyc = cycle(po)
        if cyc is None or len(po) < 2 * len(cyc) or len(pe) < 2:
            # Too few changes to see a cycle: then the two sequences have to be the same as far as both go
            n = min(len(po), len(pe))
            if n >= 3 and po[:n] == pe[:n]:
                print("%-20s same order, too few changes to see a cycle: %s (original %d changes, engine %d)" % (name, po[:n], len(po), len(pe)))
            else:
                print("%-20s not enough changes to tell (original %d, engine %d)" % (name, len(po), len(pe)))
                status = max(status, 1)
        elif follows(cyc, pe):
            # How many steps a picture stays, against the first region's. The bird waits for random numbers: only the order counts for it.
            slow_e, slow_o = round(usual_gap(e) / float(unit_e)), round(usual_gap(o) / float(unit_o))
            if name not in RANDOM_PAUSES and slow_e != slow_o:
                print("%-20s same cycle, but a picture stays %d steps in the engine and %d in the original" % (name, slow_e, slow_o))
                status = 1
            else:
                print("%-20s same cycle: %d pictures%s (original %d changes, engine %d)" % (
                    name, len(cyc), "" if name in RANDOM_PAUSES else ", each for %d steps" % slow_o, len(po), len(pe)))
        else:
            print("%-20s DIFFERENT: original cycle %s, engine %s..." % (name, cyc, pe[:24]))
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
