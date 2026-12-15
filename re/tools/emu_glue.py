#!/usr/bin/env python3
"""Run the game's own glue-file block decompressor (10b8:0368) in Unicorn and compare it with the
independent Python model in glue_probe.py, over every compressed glue file.

Usage: emu_glue.py [--mutants] [file ...]      (default: every compressed glue file in the game folder)
Run with re/.venv/bin/python -I? No: it imports glue_probe from this folder, so run it from re/tools.
"""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glue_probe
from ne_unicorn import Machine, SCRATCH_SEL

SRC_OFF = 0x0100          # source blocks live in the first 64 KB of the scratch segment (16-bit offset)
DST_OFF = 0x200000        # output area, far above the source


def real_decompress(m, data):
    """Decode a whole glue file the way 10d0 drives the block routine, but with the original routine."""
    out_len = 0
    pos = 0
    while pos < len(data):
        chunk = data[pos:pos + 0x800]
        pos += 0x800
        if len(chunk) == 0x800:
            budget, blk = 0x7F8, chunk
        else:
            budget, blk = len(chunk), chunk + bytes(0x100)
        m.write(SCRATCH_SEL, SRC_OFF, blk)
        eax, _ = m.call_far(0x10B8, 0x0368, [
            (SCRATCH_SEL, 2), (DST_OFF + out_len, 4),      # destination: selector, then 32-bit offset
            (SCRATCH_SEL, 2), (SRC_OFF, 2),                # source far pointer: selector, then offset
            (budget, 2)], pop=12)
        out_len += eax & 0xFFFFFFFF
    return bytes(m.read(SCRATCH_SEL, DST_OFF, out_len))


VARIANT = None   # None = the model; otherwise a deliberately wrong copy (--mutants)


def model_block(src, inlen, out, taint):
    """The model of glue_probe.decompress_block, plus a record of bytes that depend on a read of
    memory the routine has not written yet (the model has to guess those; the real code reads whatever
    its earlier 4-byte chunk copies left there). `taint` holds output positions that are guesses."""
    pos = 0
    consumed = 0
    while True:
        flags = src[pos]
        pos += 1
        for _ in range(8):
            bit = flags & 1
            flags >>= 1
            if VARIANT == 'flagnot':
                bit ^= 1
            if bit:
                out += src[pos:pos + 2]
                pos += 2
            else:
                w = src[pos] | (src[pos + 1] << 8)
                pos += 2
                n = (w & 15) + (4 if VARIANT == 'len+1' else 3)
                d = (w >> 4) + (2 if VARIANT == 'dist+1' else 1)
                start = len(out) - d
                for i in range(n):
                    chunk = (i // 4) * 4 if VARIANT != 'bytecopy' else i
                    src_i = start + i
                    if src_i < 0 or src_i >= len(out) - (i - chunk):
                        taint.add(len(out))
                        out.append(0)
                    else:
                        if src_i in taint:
                            taint.add(len(out))
                        out.append(out[src_i])
        consumed += 17
        if consumed >= inlen:
            return pos


def python_model(data):
    out = bytearray()
    taint = set()
    pos = 0
    while pos < len(data):
        chunk = data[pos:pos + 0x800]
        pos += 0x800
        if len(chunk) == 0x800:
            model_block(chunk, 0x7F8, out, taint)
        else:
            model_block(chunk + bytes(0x100), len(chunk), out, taint)
    return bytes(out), taint


MODEL_BYTES = 0x800 * 64     # the Python model is slow: compare it only on the first 64 blocks of each file


def own_directory(buf, limit=100000):
    """The directory at the start of a glue file: u16 count, then 20-byte records (name 12, size u32, offset u32)."""
    if len(buf) < 2:
        return None
    n = struct.unpack_from("<H", buf, 0)[0]
    if n > limit or 2 + 20 * n > len(buf):
        return None
    return [(buf[2 + i * 20:14 + i * 20].rstrip(b"\0").decode("latin1"),) + struct.unpack_from("<II", buf, 14 + i * 20)
            for i in range(n)]


def directory_ok(out, entries):
    """The glue file's own directory (first bytes of the decoded output) must equal the GFILE.HDR entries for it."""
    return own_directory(out) == [tuple(e) for e in entries]


def engine_is_compressed(data):
    """Python copy of GlueArchive::isCompressed() in the engine (engines/darkseed2/resources.cpp)."""
    fsize = len(data)
    num = struct.unpack_from("<H", data, 0)[0]
    if fsize <= num * 22:
        return True
    p = 2
    for _ in range(num):
        for ch in data[p:p + 12]:
            if ch == 0:
                break
            if not (48 <= ch <= 57 or 65 <= ch <= 90 or 97 <= ch <= 122) and ch not in (ord("."), ord("_")):
                return True
        p += 12
        size, off = struct.unpack_from("<II", data, p)
        p += 8
        if size + off > fsize:
            return True
    return False


def compare_one(path):
    """Returns (name, status, detail). status: same / guessed / diff / raw."""
    import glue_verify
    data = open(path, "rb").read()
    name = os.path.basename(path)
    names, ent = glue_verify.header()
    gi = [n.upper() for n in names].index(name.upper())
    entries = [(nm, sz, o) for g, nm, sz, o in ent if g == gi]
    engine_says = engine_is_compressed(data)
    try:
        got = real_decompress(Machine(), data)
    except Exception as e:
        why = "raw directory equals GFILE.HDR: raw file" if own_directory(data) == [tuple(e2) for e2 in entries] else "not decodable"
        return name, "raw", "real routine failed (%s); %s%s" % (str(e)[:40], why, "" if not engine_says else " [ENGINE HEURISTIC DISAGREES]")
    if not directory_ok(got, entries):
        why = "raw directory equals GFILE.HDR: raw file" if own_directory(data) == [tuple(e) for e in entries] else "not decodable"
        return name, "raw", "decoded output does not match the GFILE.HDR directory (%s)%s" % (why, "" if not engine_says else " [ENGINE HEURISTIC DISAGREES]")
    if not engine_says:
        return name, "diff", "decodes, but the engine heuristic says raw [ENGINE HEURISTIC DISAGREES]"
    head = data[:MODEL_BYTES]
    want, taint = python_model(head)
    n = len(want)
    got_head = real_decompress(Machine(), head)
    if got_head[:n] != want[:n]:
        diffs = [i for i in range(min(len(got_head), n)) if got_head[i] != want[i] and i not in taint]
        if diffs or len(got_head) != n:
            return name, "diff", "model differs from the real routine, first strict difference at %s" % (diffs[0] if diffs else "length")
        return name, "guessed", "%d bytes of the first %d KB are model-guessed" % (len(taint), MODEL_BYTES // 1024)
    return name, "same", "%d model-guessed bytes" % len(taint)


def mutants():
    global VARIANT
    path = glue_probe.GAME + 'GL00_TXT.000'
    data = open(path, 'rb').read()[:MODEL_BYTES]
    got = real_decompress(Machine(), data)
    for v in ('len+1', 'dist+1', 'flagnot', 'bytecopy'):
        VARIANT = v
        try:
            want, taint = python_model(data)
            diffs = [i for i in range(min(len(got), len(want))) if got[i] != want[i] and i not in taint]
            caught = bool(diffs) or len(got) != len(want)
        except Exception:
            caught = True
        print('wrong model %-9s %s' % (v, 'caught' if caught else 'NOT CAUGHT'))
    VARIANT = None


def main():
    from multiprocessing import Pool
    if '--mutants' in sys.argv:
        return mutants()
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    game = glue_probe.GAME
    if not files:
        import glue_verify
        names, _ = glue_verify.header()
        files = [game + n for n in names]
    counts = {"same": 0, "guessed": 0, "diff": 0, "raw": 0}
    raw_proven = 0
    with Pool(8) as pool:
        for name, status, detail in pool.imap(compare_one, files):
            counts[status] += 1
            if status == "raw":
                raw_proven += "raw directory equals" in detail
            if status in ("diff", "raw"):
                print("%-5s %-16s %s" % (status.upper(), name, detail))
    print("glue files: decoded by the original routine and matching the GFILE.HDR directory: %d "
          "(%d of them identical to the model on the first %d KB, %d identical except model-guessed bytes, %d DIFFERENT); "
          "raw files skipped: %d (of which %d proven raw: their own directory equals GFILE.HDR as stored)" % (
              counts["same"] + counts["guessed"] + counts["diff"], counts["same"], MODEL_BYTES // 1024,
              counts["guessed"], counts["diff"], counts["raw"], raw_proven))


if __name__ == "__main__":
    main()
