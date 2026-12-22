#!/usr/bin/env python3
"""Run one session in the headless original and in the engine and compare the game state at checkpoints.

Usage (from re/): .venv/bin/python tools/trace_compare.py harness/sessions/NAME.txt
Session lines, in play order: `choose N` (conversation line), `go|use|look X Y` (a click with that cursor).
Checkpoints: after the opening talk, then after each click. Compared: room, position, facing, cursor and every
variable by name. SysRandom* is ignored; differences listed in harness/known.txt are reported but do not fail.
Exit status: 0 no unlisted difference, 1 difference, 2 a run did not get through the session.
Build the engine first with harness/build.sh. DS2_HARNESS_OUT selects another engine build.
`--orig-cache FILE` keeps the original's states in FILE (written when it is missing, read when it exists).
"""
import contextlib
import fnmatch
import io
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))
FIELDS = ("room", "mike_x", "mike_y", "facing", "cursor")


def read_session(path):
    return [l.split() for l in open(path) if l.split() and not l.startswith("#")]


def original(session):
    import headless
    # With no click to wait for, stop just after the talk, as in the calibration against the save
    ticks = "60000" if any(s[0] != "choose" for s in session) else "14000"
    args = ["--ticks", ticks, "--click", "40:315:225"]
    for step in session:
        if step[0] == "choose":
            args += ["--choose", step[1]]
        else:
            args += ["--do", ":".join(step)]
    saved, sys.argv = sys.argv, [sys.argv[0]] + args
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        m = headless.main()
    sys.argv = saved
    points = m.checkpoints or [dict(m.state(), values=m.variables())]
    for p in points:
        p["room"] = p.pop("mode", p.get("room"))
    return points, log.getvalue()


def engine(session, shots=None):
    """Run the session in the engine. With a folder in `shots`, the screen is also saved at every checkpoint (eng_N.raw)."""
    script = ["title", "click 315 225"]
    label = "start"
    count = 0

    def checkpoint(label):
        nonlocal count
        out = ["idle", "dump " + label]
        if shots:
            # The picture is taken when nothing moves on the screen any more
            # (and again a moment later: what moves between the two pictures is animated)
            out = ["idle", "still", "dump " + label, "shot %s/eng_%d.raw" % (shots, count), "wait 800",
                   "shot %s/eng_%d_b.raw" % (shots, count)]
        count += 1
        return out
    for step in session:
        if step[0] == "choose":
            script.append(" ".join(step))
        else:
            # A checkpoint closes the step before this click, with any conversation lines that followed it
            script += checkpoint(label) + [" ".join(step)]
            label = ":".join(step)
    script += checkpoint(label)
    script.append("quit")
    path = os.path.join(OUT, "session.txt")
    with open(path, "w") as f:
        f.write("\n".join(script) + "\n")
    status = subprocess.run([os.path.join(RE, "harness", "run.sh"), path]).returncode
    state = os.path.join(OUT, "run", "state.jsonl")
    lines = [json.loads(l) for l in open(state)] if os.path.exists(state) else []
    points = [p for p in lines if "label" in p and p["label"] != "timeout"]
    for p in points:
        p["room"] = int(p["room"]) if p["room"].isdigit() else p["room"]
    return points, status


def known_row(name, label, known):
    """A listed entry is a variable or field name, or name@checkpoint for one checkpoint only."""
    return next((row for pattern, row in known
                 if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch("%s@%s" % (name, label), pattern)), None)


def compare(a, b, known, fields):
    """Differences between an original checkpoint and an engine one: (unlisted, listed)."""
    diffs = [(k, a.get(k), b.get(k)) for k in fields if a.get(k) != b.get(k)]
    va = {k.lower(): v for k, v in a["values"].items()}
    vb = {k.lower(): v for k, v in b["values"].items()}
    diffs += [(k, va.get(k), vb.get(k)) for k in sorted(set(va) | set(vb))
              if va.get(k) != vb.get(k) and not k.startswith("sysrandom")]
    label = b["label"]
    new = [d for d in diffs if not known_row(d[0], label, known)]
    old = [(d, known_row(d[0], label, known)) for d in diffs if known_row(d[0], label, known)]
    return new, old


def main():
    session = read_session(sys.argv[1])
    known = [tuple(s) for s in read_session(os.path.join(RE, "harness", "known.txt"))]
    want = 1 + sum(s[0] != "choose" for s in session)
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    if cache and os.path.exists(cache):
        saved = json.load(open(cache))
        a, log = saved["points"], saved["log"]
    else:
        a, log = original(session)
        if cache:
            json.dump({"points": a, "log": log}, open(cache, "w"))
    b, status = engine(session)
    failed = 0
    for i in range(min(len(a), len(b))):
        # With clicks to come, the original's first checkpoint is taken after the cursor mode was set for the first one
        fields = FIELDS[:-1] if i == 0 and want > 1 else FIELDS
        new, old = compare(a[i], b[i], known, fields)
        label = b[i]["label"]
        print("checkpoint %d (%s): %s" % (i, label, "DIFFERS" if new else "same"))
        for name, va, vb in new[:20]:
            print("    %-22s original %s, engine %s" % (name, va, vb))
        if len(new) > 20:
            print("    ... %d more" % (len(new) - 20))
        if old:
            print("    listed: %s" % ", ".join("%s %s/%s (%s)" % (d[0], d[1], d[2], row) for d, row in old
                                                if not d[0].startswith("aaaa")))
        failed += bool(new)
    if len(a) < want or len(b) < want or status:
        print("INCOMPLETE: checkpoints wanted %d, original %d, engine %d (engine exit %d)" % (want, len(a), len(b), status))
        print("\n".join(log.splitlines()[-4:]))
        return 2
    print("RESULT: %d of %d checkpoints differ" % (failed, want))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
