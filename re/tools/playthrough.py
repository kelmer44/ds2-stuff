#!/usr/bin/env python3
"""Play Dark Seed II from a new game to the end credits in the headless engine.

Usage: re/tools/playthrough.py [--screens [DIR]]

Runs re/harness/playthrough.txt and fails unless the game ends in the credits room.
--screens also saves a picture after every action, plus contact sheets, to DIR
(default: local-media/playthrough, whose PNG files are replaced).
Build the engine first with re/harness/build.sh.
"""
import argparse, glob, json, os, struct, subprocess, sys, tempfile, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROUTE = os.path.join(ROOT, 're/harness/playthrough.txt')
OUT = os.environ.get('DS2_HARNESS_OUT', os.path.join(ROOT, 'analysis/engine-harness'))
CREDITS_ROOM = '0999'


def script(shots):
    """The route, with a screen capture after every action if shots is a folder."""
    out, pending, n = [], False, 0

    def name():
        nonlocal n
        n += 1
        return os.path.join(shots, '%03d.raw' % n)

    for line in open(ROUTE).read().split('\n'):
        if not line:
            continue
        word = line.split()[0]
        if shots:
            if pending and word in ('act', 'choose', 'go', 'click', 'hold'):
                out.append('screen ' + name())
                pending = False
            if word == 'hold':
                line += ' ' + name()  # taken while the bar is open
            if word in ('act', 'go'):
                pending = True
        out.append(line)
    if shots and pending:
        out.append('screen ' + name())
    return '\n'.join(out + ['dump end', 'quit']) + '\n'


def load(path):
    data = open(path, 'rb').read()
    head = data.index(b'\n')
    w, h = map(int, data[:head].split())
    data = data[head + 1:]
    palette, pixels = data[:768], data[768:768 + w * h]
    return w, h, [b''.join(palette[c * 3:c * 3 + 3] for c in pixels[y * w:(y + 1) * w]) for y in range(h)]


def png(path, w, h, rows):
    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r for r in rows))) + chunk(b'IEND', b''))


def pictures(raw, dest):
    """Turn the captures into PNG files and contact sheets of 6 by 8 quarter-size pictures."""
    os.makedirs(dest, exist_ok=True)
    for old in glob.glob(os.path.join(dest, '*.png')):
        os.remove(old)
    thumbs = []
    for path in sorted(glob.glob(os.path.join(raw, '*.raw'))):
        w, h, rows = load(path)
        png(os.path.join(dest, os.path.basename(path)[:-4] + '.png'), w, h, rows)
        thumbs.append([b''.join(rows[y][x * 3:x * 3 + 3] for x in range(0, w, 4)) for y in range(0, h, 4)])
    cols, per = 6, 48
    for start in range(0, len(thumbs), per):
        sheet = thumbs[start:start + per]
        sheet += [[bytes(480)] * 120] * (-len(sheet) % cols)
        rows = []
        for r in range(0, len(sheet), cols):
            rows += [b'\xff\xff\xff'.join(sheet[r + c][y] for c in range(cols)) for y in range(120)]
            rows.append(b'\xff' * ((160 * cols + cols - 1) * 3))
        png(os.path.join(dest, 'sheet_%d.png' % (start // per + 1)), 160 * cols + cols - 1, len(rows), rows)
    print('%d pictures in %s' % (len(thumbs), dest))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--screens', nargs='?', const=os.path.join(ROOT, 'local-media/playthrough'), metavar='DIR')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'script.txt')
        with open(path, 'w') as f:
            f.write(script(tmp if args.screens else None))
        code = subprocess.run([os.path.join(ROOT, 're/harness/run.sh'), path, '60000']).returncode
        log = open(os.path.join(OUT, 'run/engine.log'), errors='replace').read().split('\n')
        room = None
        if code == 0:
            state = open(os.path.join(OUT, 'run/state.jsonl')).read().strip().split('\n')
            room = json.loads(state[-1]).get('room')
        if code != 0 or str(room) != CREDITS_ROOM:
            print('\n'.join([line[:160] for line in log if line.startswith(('driver', 'DRIVER act'))][-10:]))
            sys.exit('FAILED: exit %d, room %s. See %s/run/engine.log' % (code, room, OUT))
        if args.screens:
            pictures(tmp, args.screens)
    print('OK: reached the credits')


if __name__ == '__main__':
    main()
