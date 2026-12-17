"""Record the headless original's screen on every timer tick: a line per tick (clock, hash) and a raw frame when it changes.
Usage (from re/): .venv/bin/python tools/film_orig.py OUTDIR headless-args...   (frames: NNNN_CLOCK.raw = 'W H\n' + 768 palette bytes + indices)"""
import sys, os, struct, json, io, contextlib, hashlib
RE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RE + "/tools")
import headless
H = headless.Headless
out = sys.argv[1]
sys.argv = [sys.argv[0]] + sys.argv[2:]
os.makedirs(out, exist_ok=True)
orig = H.scripted_tick
st = {"hash": None, "n": 0, "choices": 0}
lines = []
def tick(self):
    pal = self.last_picture_palette or self.colors
    palb = b"".join(bytes(pal[i]) for i in range(256))
    h = hashlib.md5(bytes(self.frame) + palb).hexdigest()[:10]
    nchoice = sum(1 for t, k, s in self.log if k == "choice")
    ev = ""
    if nchoice != st["choices"]:
        st["choices"] = nchoice
        ev = "choice%d" % nchoice
    if h != st["hash"] or ev:
        st["hash"] = h
        st["n"] += 1
        v = {k.lower(): x for k, x in self.variables().items()}
        lines.append("%d %d %s %s T0=%s T1=%s T2=%s M=%s" % (st["n"], self.clock, h, ev, v.get("systalking0"), v.get("systalking1"), v.get("systalking2"), v.get("showmike")))
        with open("%s/%04d_%d.raw" % (out, st["n"], self.clock), "wb") as f:
            f.write(b"640 480\n" + palb + bytes(self.frame))
    return orig(self)
H.scripted_tick = tick
log = io.StringIO()
with contextlib.redirect_stdout(log):
    m = headless.main()
open(out + "/film.txt", "w").write("\n".join(lines) + "\n")
print(len(lines), "frames; last clock", m.clock)
