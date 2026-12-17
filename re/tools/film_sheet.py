"""Contact sheet of recorded frames. Usage: python3 film_sheet.py DIR FIRST LAST STEP OUT.png (system python, needs PIL)."""
import sys, glob, os
from PIL import Image
d, first, last, step, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
files = sorted(glob.glob(d + "/*.raw"))
sel = [f for f in files if first <= int(os.path.basename(f).split("_")[0]) <= last][::step]
tw, th, cols = 213, 160, 5
rows = (len(sel) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * (th + 14)), "white")
from PIL import ImageDraw
dr = ImageDraw.Draw(sheet)
for i, f in enumerate(sel):
    data = open(f, "rb").read()
    nl = data.index(b"\n") + 1
    w, h = map(int, data[:nl].split())
    pal = data[nl:nl + 768]
    px = data[nl + 768:]
    im = Image.frombytes("P", (w, h), px)
    im.putpalette(pal)
    im = im.convert("RGB").resize((tw, th))
    x, y = (i % cols) * tw, (i // cols) * (th + 14)
    sheet.paste(im, (x, y + 14))
    dr.text((x + 2, y), os.path.basename(f)[:-4], fill="black")
sheet.save(out)
print(len(sel), "frames")
