#!/usr/bin/env python3
"""Read Dark Seed II's glue files: list the files inside, print the text ones, search them,
and draw a room's geometry. It only reads the game folder.

  ds2dump.py GAMEDIR list [PATTERN]        files inside the glues, e.g. list 'room01*'
  ds2dump.py GAMEDIR cat NAME              print one file, e.g. cat OBJ_0101.DAT
  ds2dump.py GAMEDIR grep REGEX [PATTERN]  search text files, e.g. grep '^Picture=' 'obj_*'
  ds2dump.py GAMEDIR map ROOM OUT.svg      walk grid and clickable areas of a room, e.g. map 0101 r.svg

Text is printed as the engine reads it (comments and all), decoded as Windows-1252.
"""
import fnmatch
import glob
import os
import re
import struct
import sys


def is_compressed(data):
    """The engine's guess (GlueArchive::isCompressed)."""
    count = struct.unpack_from("<H", data, 0)[0]
    if len(data) <= count * 22:
        return True
    for i in range(count):
        entry = 2 + i * 20
        name = data[entry:entry + 12].split(b"\0")[0]
        if any(not (chr(c).isalnum() or c in b"._") for c in name):
            return True
        size, offset = struct.unpack_from("<II", data, entry + 12)
        if size + offset > len(data):
            return True
    return False


def decompress_block(src, length, out):
    pos = 0
    consumed = 0
    while True:
        flags = src[pos]
        pos += 1
        for _ in range(8):
            if flags & 1:
                out += src[pos:pos + 2]
                pos += 2
            else:
                word = src[pos] | (src[pos + 1] << 8)
                pos += 2
                count = (word & 15) + 3
                start = len(out) - ((word >> 4) + 1)
                for i in range(count):
                    at = start + i
                    chunk = (i // 4) * 4
                    out.append(out[at] if 0 <= at < len(out) - (i - chunk) else 0)
            flags >>= 1
        consumed += 17
        if consumed >= length:
            return


def read_glue(path):
    data = open(path, "rb").read()
    if not is_compressed(data):
        return data
    out = bytearray()
    for pos in range(0, len(data), 0x800):
        chunk = data[pos:pos + 0x800]
        if len(chunk) == 0x800:
            decompress_block(chunk, 0x7F8, out)
        else:
            decompress_block(chunk + bytes(0x100), len(chunk), out)
    return bytes(out)


class Game:
    def __init__(self, folder):
        self.files = {}  # upper case name -> (glue path, offset, size)
        self.cache = {}
        for path in sorted(glob.glob(os.path.join(folder, "*.000"))):
            data = self.glue(path)
            for i in range(struct.unpack_from("<H", data, 0)[0]):
                entry = 2 + i * 20
                name = data[entry:entry + 12].split(b"\0")[0].decode("latin-1").upper()
                size, offset = struct.unpack_from("<II", data, entry + 12)
                self.files.setdefault(name, (path, offset, size))
        if not self.files:
            sys.exit("no glue files (*.000) in " + folder)

    def glue(self, path):
        if path not in self.cache:
            self.cache[path] = read_glue(path)
        return self.cache[path]

    def read(self, name):
        path, offset, size = self.files[name.upper()]
        return self.glue(path)[offset:offset + size]

    def names(self, pattern="*"):
        return sorted(n for n in self.files if fnmatch.fnmatch(n, pattern.upper()))

    def lines(self, name):
        return self.read(name).decode("cp1252", "replace").replace("\r", "").split("\n")


def bmp_pixels(data):
    """8 bit BMP, uncompressed or RLE8, as rows from top to bottom."""
    offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    compression = struct.unpack_from("<I", data, 30)[0]
    rows = [[0] * width for _ in range(height)]
    if compression == 0:
        stride = (width + 3) & ~3
        for y in range(height):
            start = offset + y * stride
            rows[height - 1 - y] = list(data[start:start + width])
        return width, height, rows
    pos, x, y = offset, 0, 0
    while pos + 1 < len(data):
        count, value = data[pos], data[pos + 1]
        pos += 2
        if count:
            for _ in range(count):
                if x < width and y < height:
                    rows[height - 1 - y][x] = value
                x += 1
        elif value == 0:
            x, y = 0, y + 1
        elif value == 1:
            break
        elif value == 2:
            x, y = x + data[pos], y + data[pos + 1]
            pos += 2
        else:
            for i in range(value):
                if x < width and y < height:
                    rows[height - 1 - y][x] = data[pos + i]
                x += 1
            pos += value + (value & 1)
    return width, height, rows


def settings(game, name):
    """The key and value of each line, without comments, as the engine splits them."""
    for line in game.lines(name):
        key, equals, value = line.split(";")[0].partition("=")
        if equals:
            yield key.strip().lower(), value.strip()


def room_map(game, room):
    walk, top, cell = None, 0, 10
    for key, value in settings(game, "ROOM%s.DAT" % room):
        if key == "walkmap":
            args = value.split()
            walk = args[0].rstrip(",")
            if len(args) == 3:
                top, cell = int(args[1].rstrip(",")), int(args[2])
    objects, current = [], None
    for key, value in settings(game, "OBJ_%s.DAT" % room):
        if key == "objdesc":
            current = [value, None]
            objects.append(current)
        elif key == "objxy" and current:
            current[1] = [int(v.strip(",")) for v in value.split()]

    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480" '
           'font-family="Helvetica,Arial,sans-serif" font-size="11">',
           '<rect width="640" height="480" fill="#202020"/>']
    if walk:
        name = walk.upper() if "." in walk else walk.upper() + ".BMP"
        width, height, rows = bmp_pixels(game.read(name))
        for y in range(height):
            for x in range(width):
                if rows[y][x]:
                    out.append('<rect x="%d" y="%d" width="9.5" height="%d.5" fill="#3f7f4f"/>'
                               % (x * 10, top + y * cell, cell - 1))
    for name, area in objects:
        if not area:
            continue
        left, upper, right, bottom = area
        label = name.replace("&", "&amp;").replace("<", "&lt;")
        out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#ffd060"/>'
                   % (left, upper, right - left, bottom - upper))
        out.append('<text x="%d" y="%d" fill="#ffd060">%s</text>' % (left + 3, upper + 12, label))
    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    game, command, args = Game(sys.argv[1]), sys.argv[2], sys.argv[3:]
    if command == "list":
        for name in game.names(args[0] if args else "*"):
            path, _, size = game.files[name]
            print("%-12s %8d  %s" % (name, size, os.path.basename(path)))
    elif command == "cat" and args:
        print("\n".join(game.lines(args[0])))
    elif command == "grep" and args:
        expression = re.compile(args[0], re.IGNORECASE)
        pattern = args[1] if len(args) > 1 else "*.DAT"
        for name in game.names(pattern):
            for number, line in enumerate(game.lines(name), 1):
                if expression.search(line):
                    print("%s:%d: %s" % (name, number, line.strip()))
    elif command == "map" and len(args) == 2:
        with open(args[1], "w") as handle:
            handle.write(room_map(game, args[0]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
