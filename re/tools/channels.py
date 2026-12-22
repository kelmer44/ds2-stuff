#!/usr/bin/env python3
"""Compare what the player sees and hears in the original and in the engine for one session.

Usage (from re/): .venv/bin/python tools/channels.py harness/sessions/NAME.txt [--orig-cache FILE]
Channels: subtitles (the strings drawn), sounds (WAV files started), music (MIDI files), movies (AVI files), choices
(which line was picked). Each side is cut into segments at the conversation picks and every channel is compared
inside a segment: same items in the same order. Needs harness/build.sh first. Exit status 0 same, 1 differences.
Limits: text is compared, not its position; the engine's subtitle text is rebuilt by the harness driver from the
talk manager's pieces; the original has no output for a sound that fails to load, the engine logs only what it plays.
"""
import ast
import contextlib
import io
import json
import os
import re
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
CHANNELS = ("subtitle", "sound", "music", "movie")


def read_session(path):
    return [l.split() for l in open(path) if l.split() and not l.startswith("#")]


def base(name):
    return re.sub(r"\.[A-Za-z0-9]+$", "", name).upper()


def original_events(session, cache=None):
    """[(kind, value)] in play order; ("pick", n) marks a conversation pick."""
    if cache and os.path.exists(cache):
        raw = [tuple(e) for e in json.load(open(cache))]
    else:
        import headless
        ticks = "60000" if any(s[0] != "choose" for s in session) else "14000"
        args = ["--ticks", ticks, "--click", "40:315:225"]
        for step in session:
            args += ["--choose", step[1]] if step[0] == "choose" else ["--do", ":".join(step)]
        saved, sys.argv = sys.argv, [sys.argv[0]] + args
        with contextlib.redirect_stdout(io.StringIO()):
            m = headless.main()
        sys.argv = saved
        raw = m.events
        if cache:
            json.dump(raw, open(cache, "w"))
    out, last_text = [], None
    for _clock, kind, text in raw:
        if kind == "choice" and text.startswith("picked"):
            out.append(("pick", text.split()[1]))
        elif kind == "file" and re.fullmatch(r"[\w]+\.wav", text, re.I):
            out.append(("sound", base(text)))
        elif kind == "file" and re.fullmatch(r"[\w]+\.mid", text, re.I):
            out.append(("music", base(text)))
        elif kind == "mci" and text.lower().startswith("open sequencer!"):
            out.append(("music", re.sub(r"(FM|GM)$", "", base(text.split("\\")[-1].split()[0]))))
        elif kind == "mci" and text.lower().startswith("open avivideo!"):
            out.append(("movie", base(text.split("!", 1)[1].split()[0])))
        elif kind == "text" and text.startswith("DrawText"):
            string = ast.literal_eval(text.split(" ", 4)[4])   # the repr the stand-in wrote
            if string and string != last_text:
                out.append(("subtitle", string))
            if string:
                last_text = string
    return out


def engine_events(session):
    import trace_compare
    os.environ["DS2_ARGS"] = "--debugflags=Sound,Music,Movie -d2"
    trace_compare.engine(session)
    out, last_text = [], None
    for line in open(os.path.join(OUT, "run", "engine.log"), errors="replace"):
        line = line.rstrip("\n")
        m = re.match(r'Playing sound "(.*)"', line)
        if m:
            out.append(("sound", base(m.group(1))))
        m = re.match(r'Playing MIDI "(.*)"', line)
        if m:
            out.append(("music", base(m.group(1))))
        m = re.match(r'Playing movie "(.*)"', line)
        if m:
            out.append(("movie", base(m.group(1))))
        m = re.match(r"DRIVER say \d+ (\S+) wav", line)
        if m:
            out.append(("sound", base(m.group(1))))
        m = re.match(r"DRIVER choice \d+ (\d+)", line)
        if m:
            out.append(("pick", m.group(1)))
        m = re.match(r"DRIVER subtitle \d+ (.*)", line)
        if m:
            string = re.sub(r"\\u([0-9a-f]{4})", lambda g: chr(int(g.group(1), 16)), m.group(1))
            if string != last_text:
                out.append(("subtitle", string))
            last_text = string
    return out


def read_known():
    """harness/channels_known.txt, tab separated. `rewrite CHANNEL REGEX REPLACEMENT ROW`: the original's value is rewritten to
    what the engine should show until ROW is done. `ignore CHANNEL original|engine VALUE ROW`: that item is expected on one side only.
    `normalize CHANNEL REGEX REPLACEMENT`: both sides' values are rewritten before comparing (for what the game picks at random)."""
    rewrites, ignores, normals = [], [], []
    path = os.path.join(RE, "harness", "channels_known.txt")
    if os.path.exists(path):
        for line in open(path):
            if line.startswith("#") or not line.strip():
                continue
            f = line.rstrip("\n").split("\t")
            if f[0] == "rewrite":
                rewrites.append((f[1], re.compile(f[2]), f[3].replace("\\n", "\n"), f[4]))
            elif f[0] == "ignore":
                ignores.append((f[1], f[2], f[3], f[4]))
            elif f[0] == "normalize":
                normals.append((f[1], re.compile(f[2]), f[3]))
    return rewrites, ignores, normals


def segments(events):
    segs, cur = [[]], 0
    for kind, value in events:
        if kind == "pick":
            segs.append([])
        else:
            segs[-1].append((kind, value))
    return segs


def main():
    session = read_session(sys.argv[1])
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    a, b = segments(original_events(session, cache)), segments(engine_events(session))
    rewrites, ignores, normals = read_known()
    differs, listed = 0, {}
    for i in range(max(len(a), len(b))):
        sa = a[i] if i < len(a) else []
        sb = b[i] if i < len(b) else []
        label = "start" if i == 0 else "after pick %d" % i
        for ch in CHANNELS:
            xa = [v for k, v in sa if k == ch]
            xb = [v for k, v in sb if k == ch]
            for kch, rx, repl in normals:
                if kch == ch:
                    xa = [rx.sub(repl, v) for v in xa]
                    xb = [rx.sub(repl, v) for v in xb]
            for kch, rx, repl, row in rewrites:
                if kch == ch:
                    new = [rx.sub(repl, v) for v in xa]
                    listed[row] = listed.get(row, 0) + sum(1 for u, v in zip(xa, new) if u != v)
                    xa = new
            for kch, side, value, row in ignores:
                if kch == ch:
                    # Only the excess on that side is expected: one more of it than on the other side
                    mine, other = (xa, xb) if side == "original" else (xb, xa)
                    if mine.count(value) > other.count(value):
                        mine.remove(value)
                        listed[row] = listed.get(row, 0) + 1
            if xa == xb:
                continue
            differs += 1
            print("%-14s %-8s DIFFERS" % (label, ch))
            for item in xa:
                if item not in xb:
                    print("    only in the original: %r" % item[:100])
            for item in xb:
                if item not in xa:
                    print("    only in the engine:   %r" % item[:100])
            if sorted(xa) == sorted(xb):
                print("    same items, different order")
    if listed:
        print("listed differences (harness/channels_known.txt): %s" % ", ".join("%s x%d" % kv for kv in sorted(listed.items())))
    total = sum(len([1 for k, _ in s if k in CHANNELS]) for s in a)
    print("RESULT: %d channel/segment differences (original %d items, engine %d)" % (
        differs, total, sum(len([1 for k, _ in s if k in CHANNELS]) for s in b)))
    return 1 if differs else 0


if __name__ == "__main__":
    sys.exit(main())
