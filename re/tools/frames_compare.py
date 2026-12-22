#!/usr/bin/env python3
"""Compare the screen of the headless original and of the engine at every checkpoint of a session.

Usage (from re/): .venv/bin/python tools/frames_compare.py harness/sessions/NAME.txt [--out DIR] [--orig-cache DIR]
              (needs Pillow: the venv has none, so this uses the system python3 for the picture work through a helper process)
Both sides run the session; at each checkpoint (after the opening talk, then after every click, when the game has been still
for a while) the screen is saved: the original's WinG bitmap (headless.py), the engine's composed screen (harness `shot`).
Pixels are compared in RGB (the palettes differ in a few entries on purpose, see P061). A difference is a pixel whose colour is
more than 24 away in any channel; differences are grouped into regions (8 pixel grid cells joined together), listed with their
size, and saved as side-by-side pictures (original | engine | difference) in the output folder.
Differences listed in harness/frames_known.txt ("CHECKPOINT x0 y0 x1 y1 ROW": a region inside that box is expected) do not fail.
Limits: the engine's cursor is not in its frame and the original's has none; subtitles and the conversation box are only in
the engine's frame, so checkpoints are compared while no talk is going on; room animations that run on a timer can differ in
phase (they show as small regions: look at them before blaming the engine). Exit status 0 same, 1 differences, 2 incomplete.
"""
import contextlib
import io
import json
import os
import subprocess
import sys

RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(RE)
sys.path.insert(0, RE + "/tools")
OUT = os.environ.get("DS2_HARNESS_OUT", os.path.join(ROOT, "analysis", "engine-harness"))


def read_session(path):
    return [l.split() for l in open(path) if l.split() and not l.startswith("#")]


def original_frames(session, folder):
    """Run the original; save its screen at each checkpoint as folder/orig_N.raw (size line, 768 palette bytes, indices)."""
    import headless
    H = headless.Headless
    saved_checkpoint = H.checkpoint
    count = [0]

    second = []

    def save(self, name):
        pal = self.last_picture_palette or self.colors
        with open("%s/%s.raw" % (folder, name), "wb") as f:
            f.write(b"640 480\n" + b"".join(bytes(pal[i]) for i in range(256)) + bytes(self.frame))

    def checkpoint(self, what):
        save(self, "orig_%d" % count[0])
        second.append(("orig_%d_b" % count[0], self.ticks + 10))
        count[0] += 1
        return saved_checkpoint(self, what)
    H.checkpoint = checkpoint

    # The game counts as busy until the picture has not changed for 36 ticks (but not for longer than 400 ticks)
    saved_busy = H.busy
    frame_state = {"hash": None, "since": 0, "start": 0}

    def busy(self):
        import hashlib
        h = hashlib.md5(bytes(self.frame)).digest()
        if h != frame_state["hash"]:
            frame_state["hash"], frame_state["since"] = h, self.ticks
        moving = self.ticks - frame_state["since"] < 36
        if not saved_busy(self):
            if not moving:
                frame_state["start"] = 0
            else:
                frame_state["start"] = frame_state["start"] or self.ticks
                if self.ticks - frame_state["start"] > 400:
                    return False
        return saved_busy(self) or moving
    H.busy = busy

    # A session without clicks has one checkpoint: when the talk is over and the game has been still for a while
    saved_tick = H.scripted_tick
    quiet = [None, 0]
    clickless = all(s[0] == "choose" for s in session)

    def tick(self):
        while second and self.ticks >= second[0][1]:
            save(self, second.pop(0)[0])
        if clickless and count[0] == 0 and not self.choices and self.ticks > 100:
            word = lambda off: __import__("struct").unpack("<h", self.read(self.dgroup, off, 2))[0]
            seen = (word(0x007c), word(0x3cae), word(0x3cb0), word(0x8e3c))
            if self.busy() or seen != quiet[0] or word(0x007c) < 100:
                quiet[0], quiet[1] = seen, 0
            else:
                quiet[1] += 1
                if quiet[1] >= 36:
                    save(self, "orig_0")
                    count[0] = 1
                    second.append(("orig_0_b", self.ticks + 10))
                    quiet[1] = -10 ** 9           # keep running a few ticks for the second picture
                    self.stop_after = self.ticks + 12
        if getattr(self, "stop_after", None) and self.ticks >= self.stop_after:
            raise headless.Stop("the talk is over")
        return saved_tick(self)
    H.scripted_tick = tick
    try:
        ticks = str(60000 + 20000 * sum(s[0] == "room" for s in session)) if any(s[0] != "choose" for s in session) else "14000"
        args = ["--ticks", ticks, "--click", "40:315:225"]
        for step in session:
            args += ["--choose", step[1]] if step[0] == "choose" else ["--do", ":".join(step)]
        old, sys.argv = sys.argv, [sys.argv[0]] + args
        with contextlib.redirect_stdout(io.StringIO()):
            m = headless.main()
        sys.argv = old
    finally:
        H.checkpoint = saved_checkpoint
        H.scripted_tick = saved_tick
        H.busy = saved_busy
    if count[0] == 0:
        # A session without clicks stops just after the talk: that is its one checkpoint
        pal = m.last_picture_palette or m.colors
        with open("%s/orig_0.raw" % folder, "wb") as f:
            f.write(b"640 480\n" + b"".join(bytes(pal[i]) for i in range(256)) + bytes(m.frame))
        count[0] = 1
    for i in range(count[0]):
        # A second picture that was not taken (the run ended first) is the same as the first: nothing known to move
        if not os.path.exists("%s/orig_%d_b.raw" % (folder, i)):
            import shutil
            shutil.copy("%s/orig_%d.raw" % (folder, i), "%s/orig_%d_b.raw" % (folder, i))
    return count[0]


def main():
    session = read_session(sys.argv[1])
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "analysis", "frames", os.path.basename(sys.argv[1])[:-4])
    cache = sys.argv[sys.argv.index("--orig-cache") + 1] if "--orig-cache" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    want = 1 + sum(s[0] != "choose" for s in session)

    folder_o = cache or out
    if cache and os.path.exists(os.path.join(cache, "orig_0.raw")):
        n_orig = len([f for f in os.listdir(cache) if f.startswith("orig_")])
    else:
        n_orig = original_frames(session, folder_o)
    import trace_compare
    points, status = trace_compare.engine(session, shots=out)
    if status:
        print("INCOMPLETE: the engine run ended with status %d" % status)
        return 2
    n_eng = len([f for f in os.listdir(out) if f.startswith("eng_")])
    if n_orig < want or n_eng < want:
        print("INCOMPLETE: checkpoints wanted %d, original %d, engine %d" % (want, n_orig, n_eng))
        return 2

    # The picture work needs Pillow: run it with the system python
    result = subprocess.run(["python3", "-W", "ignore::DeprecationWarning", "-I", os.path.join(RE, "tools", "frames_diff.py"), json.dumps({
        "pairs": [[os.path.join(folder_o, "orig_%d.raw" % i), os.path.join(out, "eng_%d.raw" % i),
                   os.path.join(folder_o, "orig_%d_b.raw" % i), os.path.join(out, "eng_%d_b.raw" % i)] for i in range(want)],
        "mike": [[p.get("mike_x"), p.get("mike_y")] for p in points[:want]],
        "labels": ["start"] + [":".join(s) for s in session if s[0] != "choose"],
        "known": os.path.join(RE, "harness", "frames_known.txt"), "out": out})], capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
