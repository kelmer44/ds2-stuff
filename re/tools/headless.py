#!/usr/bin/env python3
"""Run DARK0001.EXE from its entry point in Unicorn, with our own stand-ins for Windows 3.x. No screen, virtual clock.

Reference tool for the trace-compare (re/TRACE_COMPARE.md), not engine code. The Windows behaviour here is OUR MODEL:
message order, timers, dialogs, sound and video completion. Nothing it shows counts until calibrated against the
reference runtime. Every import that only returns a default value is counted and listed at the end of a run.

The game files are read from the original folder and never written: files the game writes go to re/captures/headless/.

Usage (from re/): .venv/bin/python tools/headless.py [--ticks N] [--click TICK:X:Y]... [--choose N]... [-v]
"""
import collections
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from unicorn import x86_const as x            # noqa: E402
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE            # noqa: E402
import ne_unicorn                             # noqa: E402
from ne_unicorn import descriptor, sel_of     # noqa: E402
import win16_stubs                            # noqa: E402

RE = os.path.dirname(HERE)
GAME = win16_stubs.GAME
REFC = os.path.join(os.path.dirname(RE), "local-media/reference/C")
OUT = os.path.join(RE, "captures", "headless")

GDT2_LIN = 0x1000000            # our larger GDT (8192 entries)
HEAP_LIN = 0x2000000
HEAP_SIZE = 0x6000000
CALLBACK_RET = ne_unicorn.STUB_RET
HINST = sel_of(30)

WM_CREATE, WM_DESTROY, WM_SIZE, WM_ACTIVATE, WM_PAINT, WM_QUIT, WM_ACTIVATEAPP = 1, 2, 5, 6, 15, 0x12, 0x1C
WM_INITDIALOG, WM_COMMAND, WM_TIMER, MM_MCINOTIFY = 0x110, 0x111, 0x113, 0x3B9


class Stop(Exception):
    pass


class Headless(ne_unicorn.Machine):
    def __init__(self, ticks=20, verbose=False):
        super().__init__()
        self.verbose = verbose
        self.max_ticks = ticks
        self.ticks = 0
        self.clock = 1000
        self.log = []
        self.defaulted = collections.Counter()
        self.timers = {}          # id -> [interval, next, hwnd, proc]
        self.queue = collections.deque()
        self.later = []           # (time, message tuple)
        self.wndclass = {}        # class name -> proc
        self.windows = {}         # hwnd -> proc
        self.ini = {}
        self.handles = 0x300
        self.cursor = (320, 240)
        self.colors = [(0, 0, 0)] * 256
        self.palettes = {}
        self.selected_pal = 0
        self.clicks = []          # (timer tick, x, y), in order
        self.choices = []         # conversation choices by position, in order
        self.script = []          # ("go"|"use"|"look", x, y), each done once the game has been idle for a while
        self.checkpoints = []
        self.pending = None       # the action whose checkpoint is still due
        self.quiet = [None, 0]    # what the idle test last saw, and for how many timer ticks
        self.natives = {}         # windows implemented here (the list box)
        self.dialogs = []
        self.listbox = None
        self.video = [0, 0, 0]    # length ms, start, end of the open video
        self.last_picture_palette = None
        self.frame = bytearray(640 * 480)
        self.bitmaps = {}
        self.dc_bitmap = {}
        self.origin = {}          # window handle -> where MoveWindow put it on the screen
        self.dc_origin = {}       # window DC -> that place
        self.blits = 0
        self.events = []          # (clock ms, kind, text) of everything noted, for tools/channels.py
        self.wavenames = {}       # WaveMix wave pointer -> name
        self.file_callers = []    # (clock, resource name, return addresses) of every load_file call
        self.uc.mem_map(GDT2_LIN, 0x10000)
        self.uc.mem_map(HEAP_LIN, HEAP_SIZE)
        self.uc.mem_write(GDT2_LIN, bytes(self.uc.mem_read(ne_unicorn.GDT_LIN, 0x400 * 8)))
        for sel, base, code in ((ne_unicorn.STUB_SEL, ne_unicorn.STUB_LIN, True),):
            self.set_desc(sel, base, 0xFFFF, code)
        d = bytes(self.uc.mem_read(ne_unicorn.GDT_LIN + (ne_unicorn.SCRATCH_SEL & ~7), 8))
        self.uc.mem_write(GDT2_LIN + ne_unicorn.SCRATCH_SEL, d)
        self.uc.reg_write(x.UC_X86_REG_GDTR, (0, GDT2_LIN, 0xFFFF, 0))
        self.free_sels = []
        self.next_sel = 0x2100
        self.heap_free = [(HEAP_LIN, HEAP_SIZE)]
        self.blocks = {}
        # the automatic data segment: static data, then the stack, then the local heap, in one 64 KB segment
        ne = self.ne
        stack, = struct.unpack_from("<H", ne.data, ne.ne + 0x12)
        seg = ne.segs[ne.autodata - 1]
        self.sp_top = (seg["min"] + stack) & ~1
        ne.sp = self.sp_top
        self.local_next = self.sp_top + 2
        self.local = {}
        self.set_desc(self.dgroup, ne_unicorn.SEG_LIN0 + (ne.autodata - 1) * ne_unicorn.SEG_STRIDE, 0xFFFF, False)
        os.makedirs(OUT, exist_ok=True)
        self.index = {}
        for root, _, files in os.walk(GAME):
            for f in files:
                self.index.setdefault(f.lower(), os.path.join(root, f))
        dos = win16_stubs.install(self)
        dos.int21 = self.int21
        self.dos_dta = (self.dgroup, 0x80)
        self.psp = self.global_alloc(0x100)
        self.env = self.global_alloc(0x200)
        env = b"PATH=C:\\WINDOWS\0TEMP=C:\\TEMP\0\0\1\0C:\\DARKSEED\\DARK0001.EXE\0"
        self.write(self.env, 0, env)
        self.write(self.psp, 0x2C, struct.pack("<H", self.env))
        self.write(self.psp, 0x80, b"\0\r")
        install(self)
        self.blocks_run = set()
        # Every named resource the game loads (the sounds, music and pictures have no name by the time they are played)
        load_file = ne_unicorn.SEG_LIN0 + (0x1088 - 0x1000) // 8 * ne_unicorn.SEG_STRIDE + 0x6b4
        self.uc.hook_add(UC_HOOK_CODE, self._load_file_hook, begin=load_file, end=load_file)
        lo = ne_unicorn.SEG_LIN0
        self.uc.hook_add(UC_HOOK_BLOCK, lambda uc, addr, size, user: self.blocks_run.add(addr),
                         begin=lo, end=lo + 31 * ne_unicorn.SEG_STRIDE)

    def _load_file_hook(self, uc, addr, size, user):
        sp = uc.reg_read(x.UC_X86_REG_ESP) & 0xFFFF
        ss, ds = uc.reg_read(x.UC_X86_REG_SS), uc.reg_read(x.UC_X86_REG_DS)
        name_off, = struct.unpack("<H", self.read(ss, sp + 8, 2))
        name = win16_stubs.cstring(self, (ds, name_off))
        self.note("file", name)
        # Who asked: the return address, then the callers up the frame chain
        ip, cs = struct.unpack("<HH", self.read(ss, sp, 4))
        chain, bp = ["%04x:%04x" % (cs, ip)], uc.reg_read(x.UC_X86_REG_EBP) & 0xFFFF
        for _ in range(4):
            try:
                nbp, rip, rcs = struct.unpack("<HHH", self.read(ss, bp, 6))
            except Exception:
                break
            chain.append("%04x:%04x" % (rcs, rip))
            if nbp <= bp:
                break
            bp = nbp
        self.file_callers.append((self.clock, name, chain))

    def executed_functions(self):
        """Ledger functions whose body holds a basic block that ran."""
        ranges = collections.defaultdict(list)
        for f in json.load(open(os.path.join(RE, "ledger.json"))):
            seg, off = [int(v, 16) for v in f["addr"].split(":")]
            ranges[(seg - 0x1000) // 8 + 1].append((off, off + max(f["size"], 1), f["addr"]))
        out = set()
        for lin in self.blocks_run:
            n, off = divmod(lin - ne_unicorn.SEG_LIN0, ne_unicorn.SEG_STRIDE)
            out.update(a for lo, hi, a in ranges.get(n + 1, []) if lo <= off < hi)
        return out

    # ---- selectors and global memory
    def set_desc(self, sel, base, limit, code, d32=False):
        gran = limit > 0xFFFFF
        self.uc.mem_write(GDT2_LIN + (sel & ~7), descriptor(base, limit >> 12 if gran else limit, code, d32, gran=gran))

    def sel_base(self, sel):
        d = bytes(self.uc.mem_read(GDT2_LIN + (sel & ~7), 8))
        return d[2] | (d[3] << 8) | (d[4] << 16) | (d[7] << 24)

    def new_sels(self, n):
        if n == 1 and self.free_sels:
            return self.free_sels.pop()
        sel = self.next_sel
        self.next_sel += 8 * n
        assert self.next_sel < 0xFFF8, "out of selectors"
        return sel

    def global_alloc(self, size):
        size = max(size, 1)
        need = (size + 0xFFF) & ~0xFFF
        for i, (base, room) in enumerate(self.heap_free):
            if room >= need:
                self.heap_free[i] = (base + need, room - need)
                break
        else:
            raise MemoryError("headless heap exhausted asking %d" % size)
        n = (size + 0xFFFF) >> 16
        sel = self.new_sels(n)
        for k in range(n):
            self.set_desc(sel + 8 * k, base + k * 0x10000, size - k * 0x10000 - 1, False)
        self.uc.mem_write(base, b"\0" * need)
        self.blocks[sel] = (base, size, need, n)
        return sel

    def global_free(self, sel):
        b = self.blocks.pop(sel, None)
        if not b:
            return
        base, size, need, n = b
        self.heap_free.append((base, need))
        self.heap_free.sort()
        merged = []
        for a, ln in self.heap_free:
            if merged and merged[-1][0] + merged[-1][1] == a:
                merged[-1] = (merged[-1][0], merged[-1][1] + ln)
            else:
                merged.append((a, ln))
        self.heap_free = merged
        if n == 1:
            self.free_sels.append(sel)

    # ---- files
    def path_for(self, name, create=False):
        base = name.replace("\\", "/").split("/")[-1].lower()
        over = os.path.join(OUT, base)
        if create or os.path.exists(over):
            return over
        return self.index.get(base)

    # ---- DOS
    def int21(self):
        uc = self.uc
        reg = lambda r: uc.reg_read(getattr(x, "UC_X86_REG_" + r))
        setr = lambda r, v: uc.reg_write(getattr(x, "UC_X86_REG_" + r), v)
        carry = lambda on: setr("EFLAGS", (reg("EFLAGS") | 1) if on else (reg("EFLAGS") & ~1))
        ax = reg("EAX") & 0xFFFF
        ah = ax >> 8
        carry(False)
        if ah == 0x30:                       # DOS version 5.0
            setr("EAX", 0x0005)
            setr("EBX", 0)
        elif ah == 0x35:                     # get vector
            setr("ES", 0)
            setr("EBX", 0)
        elif ah == 0x25:                     # set vector: ignored
            pass
        elif ah == 0x1A:
            self.dos_dta = (reg("DS"), reg("EDX") & 0xFFFF)
        elif ah == 0x2F:
            setr("ES", self.dos_dta[0])
            setr("EBX", self.dos_dta[1])
        elif ah == 0x44:                     # ioctl: standard handles are devices
            setr("EDX", 0x80D3 if (reg("EBX") & 0xFFFF) < 3 else 0)
        elif ah in (0x4E, 0x3D):
            name = win16_stubs.cstring(self, (reg("DS"), reg("EDX") & 0xFFFF))
            self.note("dos", "open/find %s -> %s" % (name, bool(self.path_for(name))))
            if not self.path_for(name):
                setr("EAX", 2)
                carry(True)
            elif ah == 0x3D:
                raise Stop("DOS open not modelled: " + name)
            else:
                setr("EAX", 0)
        elif ah == 0x3E:
            f = self.files.pop(reg("EBX") & 0xFFFF, None)
            if f:
                f.close()
        elif ah == 0x3F:
            f = self.files[reg("EBX") & 0xFFFF]
            data = f.read(reg("ECX") & 0xFFFF)
            self.write(reg("DS"), reg("EDX") & 0xFFFF, data)
            setr("EAX", len(data))
        elif ah == 0x42:
            f = self.files[reg("EBX") & 0xFFFF]
            off = (reg("ECX") & 0xFFFF) << 16 | (reg("EDX") & 0xFFFF)
            pos = f.seek(off - (1 << 32) if off & 0x80000000 else off, ax & 0xFF)
            setr("EAX", pos & 0xFFFF)
            setr("EDX", pos >> 16)
        elif ah == 0x19:
            setr("EAX", (ax & 0xFF00) | 2)
        elif ah == 0x2A:                     # date: fixed, so runs repeat
            setr("ECX", 1996)
            setr("EDX", (4 << 8) | 1)
            setr("EAX", ax & 0xFF00 | 1)
        elif ah == 0x2C:                     # time, from the virtual clock
            t = self.clock
            setr("ECX", (12 << 8) | ((t // 60000) % 60))
            setr("EDX", (((t // 1000) % 60) << 8) | ((t // 10) % 100))
        elif ah == 0x40:
            setr("EAX", reg("ECX") & 0xFFFF)
        elif ah == 0x4C:
            raise Stop("program exit, code %d" % (ax & 0xFF))
        else:
            raise Stop("int 21h AH=%02x not modelled" % ah)

    def state(self):
        """A few values of the game state, at the offsets of the save-file writer (contracts/1018_09ce.md)."""
        word = lambda off: struct.unpack("<h", self.read(self.dgroup, off, 2))[0]
        count = word(0x5cda)
        values = self.read(self.dgroup, 0x5e14, 2 * max(count, 0))
        return {"mode": word(0x007c), "mike_x": word(0x3cae), "mike_y": word(0x3cb0), "facing": word(0x8e3c),
                "cursor": word(0x770e), "speed": word(0x0046), "variables": count,
                "variables_sha": hashlib.sha1(values).hexdigest()[:12]}

    # ---- scripted play: act only when nothing is going on, and write the state down after each action
    CURSOR_MODE = {"go": 0, "use": 1, "look": 2}

    def busy(self):
        """Video, subtitle wait, pending walk-then-act, dialog up, or a room just entered."""
        word = lambda off: struct.unpack("<H", self.read(self.dgroup, off, 2))[0]
        return bool(self.dialogs or self.queue or word(0x0368) or word(0x008a) or word(0x008c) or word(0x008e)
                    or word(0x036e) or word(0x610e))

    def variables(self):
        n = struct.unpack("<h", self.read(self.dgroup, 0x5cda, 2))[0]
        values = struct.unpack("<%dh" % n, self.read(self.dgroup, 0x5e14, 2 * n))
        return {self.read(0x10e0, 0x5f0 + 25 * i, 25).split(b"\0")[0].decode("latin1"): v for i, v in enumerate(values)}

    def objects(self):
        """The room's clickable objects: rectangle, disabled word and which verbs have records (STRUCTS.md)."""
        out = []
        off, sel = struct.unpack("<HH", self.read(self.dgroup, 0x5cbe, 4))
        while sel:
            node = self.read(sel, off, 0x1c)
            left, top, right, bottom, disabled = struct.unpack_from("<hhhhh", node, 0)
            noff, nsel = struct.unpack_from("<HH", node, 0x0c)
            verbs = [v for v, at in (("look", 0x10), ("use", 0x14), ("go", 0x18)) if struct.unpack_from("<H", node, at + 2)[0]]
            out.append({"rect": (left, top, right, bottom), "disabled": disabled, "verbs": verbs})
            off, sel = noff, nsel
        return out

    def checkpoint(self, what):
        state = self.state()
        del state["variables_sha"]
        self.checkpoints.append(dict(state, after=what, tick=self.ticks, values=self.variables()))

    def scripted_tick(self):
        """Every timer tick: write the checkpoint of a finished action, then start the next one."""
        if self.pending:
            word = lambda off: struct.unpack("<h", self.read(self.dgroup, off, 2))[0]
            seen = (word(0x007c), word(0x3cae), word(0x3cb0), word(0x8e3c))
            if self.pending.startswith("room") and word(0x610e) != 0 and self.ticks - self.room_tick < 3000:
                # The room's entry section has not run yet (the game tick clears the "just entered" flag)
                self.quiet = [seen, 0]
                return
            if self.busy() or seen != self.quiet[0]:
                self.quiet = [seen, 0]
                return
            self.quiet[1] += 1
            if self.quiet[1] < 36:
                return
            self.checkpoint(self.pending)
            self.pending = None
            if not self.script:
                raise Stop("script finished")
        self.scripted_input()

    def scripted_input(self):
        """Called on every timer tick; queues the next action's messages when the game has been still for 36 ticks."""
        if not self.script or self.clicks:
            return
        word = lambda off: struct.unpack("<h", self.read(self.dgroup, off, 2))[0]
        seen = (word(0x007c), word(0x3cae), word(0x3cb0), word(0x8e3c))
        if self.busy() or seen != self.quiet[0] or not 100 <= seen[0]:
            self.quiet = [seen, 0]
            return
        self.quiet[1] += 1
        if self.quiet[1] < 36:
            return
        verb, cx, cy = self.script[0]
        hwnd = next(iter(self.windows))
        lp = cy << 16 | cx
        if verb != "room":
            # (a room step holds the room number and the room we come from: not a place on the screen, and a pointer
            # below the screen opens the inventory bar, a dialog the emulator does not model)
            self.cursor = (cx, cy)
        self.quiet[1] = 0
        if verb == "room":
            # Change room with the game's own routines (as 1058:0be2 does); cx is the room number
            if not self.checkpoints:
                self.checkpoint("start")
            self.script.pop(0)
            self.note("input", "room %d" % cx)
            self.pending = "room %d" % cx
            self.room_tick = self.ticks
            w = lambda off: struct.unpack("<H", self.read(self.dgroup, off, 2))[0]
            if cy:      # the room we come from: the variable FromRoom (the game sets it when it leaves a room)
                self.write(self.dgroup, 0x5e14 + 2 * list(self.variables()).index("FromRoom"), struct.pack("<h", cy))
            self.write(self.dgroup, 0x0044, b"\0\0")
            self.write(self.dgroup, 0x036e, b"\1\0")
            self.callback((0x1048, 0x21b0), [(w(0x6894), 2), (w(0x6892), 2)])
            self.callback((0x1050, 0x035a), [(w(0x5cc0), 2), (w(0x5cbe), 2)])
            self.queue.clear()
            self.callback((0x1048, 0x3236), [(cx, 2), (hwnd, 2)])
            self.write(self.dgroup, 0x0044, b"\1\0")
            self.write(self.dgroup, 0x036e, b"\0\0")
            return
        if word(0x770e) != self.CURSOR_MODE[verb]:  # (not for a room step, handled above)      # the right button steps the cursor mode; one step per turn
            self.note("input", "right click, cursor mode %d" % word(0x770e))
            self.queue.extend([(hwnd, 0x200, 0, lp), (hwnd, 0x204, 2, lp), (hwnd, 0x205, 0, lp)])
            return
        if not self.checkpoints:
            self.checkpoint("start")
        self.script.pop(0)
        self.note("input", "%s %d,%d" % (verb, cx, cy))
        self.pending = "%s %d,%d" % (verb, cx, cy)
        self.queue.extend([(hwnd, 0x200, 0, lp), (hwnd, 0x201, 1, lp), (hwnd, 0x202, 0, lp)])

    def screenshot(self, path):
        """The WinG bitmap with its colour table, as a PNG. Shows what our stand-ins produced, not the real screen."""
        import zlib
        w, rows = 640, 480
        lines = [bytes(self.frame[y * 640:y * 640 + 640]) for y in range(480)]
        # The game clears the system palette with a black one and Windows' answer to that is not modelled,
        # so the picture is shown with the last full palette the game made: not necessarily what the screen showed.
        pal = self.last_picture_palette or self.colors
        raw = b"".join(b"\0" + b"".join(bytes(pal[p]) for p in line) for line in lines)

        def chunk(t, d):
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, rows, 8, 2, 0, 0, 0)) +
                    chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

    # ---- logging
    def note(self, kind, text):
        self.events.append((self.clock, kind, text))
        self.log.append((self.ticks, kind, text))
        if self.verbose:
            print("  [%4d] %-6s %s" % (self.ticks, kind, text))

    # ---- calling back into the program (window procedures, timer procedures)
    def callback(self, proc, pushes):
        uc = self.uc
        saved = uc.context_save()
        saved_import, saved_reason = self.last_import, self.stop_reason
        esp = ((uc.reg_read(x.UC_X86_REG_ESP) & 0xFFFF) - 0x40) & 0xFFFE
        for val, size in pushes:
            esp -= size
            self.write(self.dgroup, esp, int(val & ((1 << (8 * size)) - 1)).to_bytes(size, "little"))
        esp -= 4
        self.write(self.dgroup, esp, struct.pack("<HH", CALLBACK_RET, ne_unicorn.STUB_SEL))
        uc.reg_write(x.UC_X86_REG_ESP, esp)
        for r in (x.UC_X86_REG_DS, x.UC_X86_REG_ES):
            uc.reg_write(r, self.dgroup)
        uc.reg_write(x.UC_X86_REG_EAX, self.dgroup)
        uc.reg_write(x.UC_X86_REG_CS, proc[0])
        self.run_until_return(proc[1])
        ax, dx = uc.reg_read(x.UC_X86_REG_EAX) & 0xFFFF, uc.reg_read(x.UC_X86_REG_EDX) & 0xFFFF
        uc.context_restore(saved)
        self.last_import, self.stop_reason = saved_import, saved_reason
        return ax | dx << 16

    def run_until_return(self, start):
        uc = self.uc
        while True:
            self.stop_reason = None
            uc.emu_start(start, 0xFFFFFFFF, timeout=120_000_000)
            if self.stop_reason == "import":
                start = self._handle_import()
                continue
            if self.stop_reason != "return":
                raise Stop("stopped (%s) at %04x:%04x" % (
                    self.stop_reason, uc.reg_read(x.UC_X86_REG_CS), uc.reg_read(x.UC_X86_REG_EIP)))
            return

    def send(self, hwnd, msg, wparam=0, lparam=0):
        if hwnd in self.natives:
            return self.natives[hwnd](msg, wparam, lparam)
        proc = self.windows.get(hwnd)
        if not proc:
            return 0
        return self.callback(proc, [(hwnd, 2), (msg, 2), (wparam, 2), (lparam, 4)])

    def start(self):
        uc = self.uc
        uc.reg_write(x.UC_X86_REG_DS, self.dgroup)
        uc.reg_write(x.UC_X86_REG_ES, self.psp)
        uc.reg_write(x.UC_X86_REG_SS, self.dgroup)
        uc.reg_write(x.UC_X86_REG_ESP, self.sp_top - 4)
        uc.reg_write(x.UC_X86_REG_CS, sel_of(self.ne.cs))
        self.run_until_return(self.ne.ip)


def install(m):
    """Stand-ins for the imports the game uses. Anything not listed returns a default and is counted."""
    h = m.import_handlers
    cstr = lambda p: win16_stubs.cstring(m, p) if p[0] else ""

    def reg(name, sig):
        def deco(fn):
            h[name] = (fn, sig)
            return fn
        return deco

    def new_handle(*_):
        m.handles += 1
        return m.handles

    # ---- start-up
    @reg("INITTASK", ("v", ""))
    def inittask(m):
        for r, v in (("EAX", m.psp), ("EBX", 0x81), ("ECX", 0x2800), ("EDX", 1), ("ESI", 0), ("EDI", HINST), ("ES", m.psp)):
            m.uc.reg_write(getattr(x, "UC_X86_REG_" + r), v)

    h["INITAPP"] = (lambda m, a: 1, ("u", "u"))
    h["WAITEVENT"] = (lambda m, a: 0, ("u", "u"))
    h["GETVERSION"] = (lambda m: 0x05000A03, ("l", ""))
    h["GETDOSENVIRONMENT"] = (lambda m: (m.env, 0), ("p", ""))

    @reg("GETMODULEFILENAME", ("i", "upi"))
    def modname(m, mod, buf, size):
        name = b"C:\\DARKSEED\\DARK0001.EXE"
        m.write(buf[0], buf[1], name + b"\0")
        return len(name)

    h["MAKEPROCINSTANCE"] = (lambda m, p, i: p, ("p", "pu"))
    h["FREEPROCINSTANCE"] = (lambda m, p: 0, ("v", "p"))

    @reg("FATALEXIT", ("v", "i"))
    def fatalexit(m, code):
        raise Stop("FatalExit %d" % code)

    @reg("FATALAPPEXIT", ("v", "up"))
    def fatalapp(m, a, p):
        raise Stop("FatalAppExit: " + cstr(p))

    # ---- memory
    h["GLOBALREALLOC"] = (lambda m, hd, size, flags: realloc(hd, size), ("u", "ulu"))
    h["GLOBALSIZE"] = (lambda m, hd: m.blocks.get(hd, (0, 0))[1], ("l", "u"))
    h["GLOBALHANDLE"] = (lambda m, s: (s << 16) | s, ("l", "u"))

    def realloc(hd, size):
        old = m.blocks[hd]
        data = bytes(m.uc.mem_read(old[0], min(old[1], size)))
        m.global_free(hd)
        new = m.global_alloc(size)
        m.uc.mem_write(m.blocks[new][0], data)
        return new

    @reg("LOCALALLOC", ("u", "uu"))
    def localalloc(m, flags, size):
        size = (max(size, 1) + 3) & ~3
        off = m.local_next
        if off + size > 0xFFF0:
            return 0
        m.local_next += size
        m.local[off] = size
        m.write(m.dgroup, off, b"\0" * size)
        return off

    h["LOCALFREE"] = (lambda m, p: 0, ("u", "u"))
    h["LOCALLOCK"] = (lambda m, p: p, ("u", "u"))
    h["LOCALUNLOCK"] = (lambda m, p: 0, ("u", "u"))
    h["LOCALSIZE"] = (lambda m, p: m.local.get(p, 0), ("u", "u"))

    @reg("ALLOCSELECTOR", ("u", "u"))
    def allocsel(m, src):
        # Win16 tiles the copy of a selector whose limit passes 64 KB: one selector per 64 KB, 8 apart.
        # The game counts on it, reaching into a picture by adding to the selector (1088:062c, 10b0:0000).
        limit = limit_of(src) if src else 0
        count = (limit >> 16) + 1
        s = m.new_sels(count)
        if src:
            base = m.sel_base(src)
            for k in range(count):
                if count == 1:
                    m.uc.mem_write(GDT2_LIN + s, bytes(m.uc.mem_read(GDT2_LIN + (src & ~7), 8)))
                else:
                    m.set_desc(s + 8 * k, base + k * 0x10000, limit - k * 0x10000, False)
        return s

    h["FREESELECTOR"] = (lambda m, s: 0, ("u", "u"))
    h["GETSELECTORBASE"] = (lambda m, s: m.sel_base(s), ("l", "u"))

    def limit_of(s):
        d = bytes(m.uc.mem_read(GDT2_LIN + (s & ~7), 8))
        v = d[0] | d[1] << 8 | (d[6] & 0xF) << 16
        return ((v << 12) | 0xFFF) if d[6] & 0x80 else v

    @reg("SETSELECTORBASE", ("u", "ul"))
    def setbase(m, s, base):
        m.set_desc(s, base, limit_of(s) or 0xFFFF, False)
        return s

    @reg("SETSELECTORLIMIT", ("u", "ul"))
    def setlimit(m, s, limit):
        m.set_desc(s, m.sel_base(s), limit, False)
        return 0

    h["GETSELECTORLIMIT"] = (lambda m, s: limit_of(s), ("l", "u"))

    # ---- files
    @reg("OPENFILE", ("i", "ppu"))
    def openfile(m, pname, ofs, style):
        name = cstr(pname)
        create = bool(style & 0x1000)
        path = m.path_for(name, create)
        m.note("file", "OpenFile %s style %04x -> %s" % (name, style, bool(path)))
        m.write(ofs[0], ofs[1], struct.pack("<BBHHH", 136, 1, 0 if path else 2, 0, 0) + name.encode("latin1")[:127] + b"\0")
        if not path or (not create and not os.path.exists(path)):
            return -1
        if style & 0x4000:          # exists
            return 1
        if style & 0x200:           # delete
            return 1
        write = create or style & 3
        if write and not path.startswith(OUT):
            raise Stop("refusing to open an original file for writing: " + name)
        hd = m._next_handle
        m._next_handle += 1
        m.files[hd] = open(path, "w+b" if create else ("r+b" if write else "rb"))
        return hd

    @reg("_LOPEN", ("i", "pi"))
    def lopen(m, pname, mode):
        return openfile(m, pname, (m.dgroup, 0xFFF0 - 140), mode & 3) if m.path_for(cstr(pname)) else -1

    @reg("_HWRITE", ("l", "upl"))
    def hwrite(m, hd, p, n):
        f = m.files[hd]
        data = bytearray()
        sel, off = p
        while len(data) < n:
            lin = off + len(data)
            take = min(n - len(data), 0x10000 - (lin & 0xFFFF))
            data += m.read(sel + 8 * (lin >> 16), lin & 0xFFFF, take)
        f.write(bytes(data))
        f.flush()
        return n

    @reg("_LCLOSE", ("u", "u"))
    def lclose(m, hd):
        f = m.files.pop(hd, None)
        if f:
            f.close()
        return 0

    # ---- profile strings: the reference install's DARKSEED.INI, then whatever the game writes (kept in memory)
    def load_ini(path):
        name = path.replace("\\", "/").split("/")[-1].lower()
        if name not in m.ini:
            sec = {}
            cur = None
            for root, _, files in os.walk(REFC):
                for f in files:
                    if f.lower() == name:
                        for line in open(os.path.join(root, f), encoding="latin1").read().splitlines():
                            if line.startswith("["):
                                cur = sec.setdefault(line.strip("[]").lower(), {})
                            elif "=" in line and cur is not None:
                                k, v = line.split("=", 1)
                                cur[k.strip().lower()] = v.strip()
                        break
            m.ini[name] = sec
        return m.ini[name]

    @reg("GETPRIVATEPROFILESTRING", ("i", "ppppip"))
    def gpps(m, sec, key, default, buf, size, path):
        v = load_ini(cstr(path)).get(cstr(sec).lower(), {}).get(cstr(key).lower(), cstr(default))
        m.note("ini", "%s [%s] %s = %r" % (cstr(path), cstr(sec), cstr(key), v))
        v = v[:max(size - 1, 0)]
        m.write(buf[0], buf[1], v.encode("latin1") + b"\0")
        return len(v)

    @reg("GETPRIVATEPROFILEINT", ("u", "ppip"))
    def gppi(m, sec, key, default, path):
        v = load_ini(cstr(path)).get(cstr(sec).lower(), {}).get(cstr(key).lower())
        m.note("ini", "%s [%s] %s = %r (int)" % (cstr(path), cstr(sec), cstr(key), v))
        try:
            return int(v.split()[0])
        except (AttributeError, ValueError, IndexError):
            return default

    @reg("WRITEPRIVATEPROFILESTRING", ("u", "pppp"))
    def wpps(m, sec, key, value, path):
        load_ini(cstr(path)).setdefault(cstr(sec).lower(), {})[cstr(key).lower()] = cstr(value)
        return 1

    # ---- display objects (no pixels are produced yet)
    CAPS = {8: 640, 10: 480, 12: 8, 14: 1, 24: 20, 38: 0x2F99, 104: 256, 106: 20, 108: 18}
    h["GETDEVICECAPS"] = (lambda m, dc, i: CAPS.get(i, 0), ("i", "ui"))
    for name, sig in (("CREATECOMPATIBLEDC", "u"), ("CREATEBRUSHINDIRECT", "p"),
                      ("LOADCURSOR", "up"), ("GETSTOCKOBJECT", "i"), ("CREATEFONT", "iiiiiuuuuuuuup"),
                      ("CREATEDIBITMAP", "uplppu")):
        h[name] = (new_handle, ("u", sig))

    def window_dc(m, hwnd):
        dc = new_handle()
        m.dc_origin[dc] = m.origin.get(hwnd, (0, 0))
        return dc
    h["GETDC"] = (window_dc, ("u", "u"))

    @reg("WinGCreateDC_inferred", ("u", ""))
    def wingdc(m):
        return new_handle()

    @reg("WinGRecommendDIBFormat_inferred", ("u", "p"))
    def wingfmt(m, p):
        m.write(p[0], p[1], struct.pack("<IiiHHIIiiII", 40, 640, 1, 1, 8, 0, 0, 0, 0, 0, 0))
        return 1

    @reg("WinGCreateBitmap_inferred", ("u", "upp"))
    def wingbmp(m, dc, info, ppbits):
        _, w, ht = struct.unpack("<Iii", m.read(info[0], info[1], 12))
        sel = m.global_alloc(((w + 3) & ~3) * abs(ht) or 1)
        m.write(ppbits[0], ppbits[1], struct.pack("<HH", 0, sel))
        hd = new_handle()
        m.bitmaps[hd] = (sel, w, ht)
        return hd

    # functions that write into the caller's memory must be real: a default would leave garbage there
    @reg("INTERSECTRECT", ("u", "ppp"))
    def intersect(m, dst, a, b):
        r1 = struct.unpack("<hhhh", m.read(a[0], a[1], 8))
        r2 = struct.unpack("<hhhh", m.read(b[0], b[1], 8))
        l, t = max(r1[0], r2[0]), max(r1[1], r2[1])
        r, bt = min(r1[2], r2[2]), min(r1[3], r2[3])
        ok = l < r and t < bt
        m.write(dst[0], dst[1], struct.pack("<hhhh", *((l, t, r, bt) if ok else (0, 0, 0, 0))))
        return int(ok)

    @reg("GETSYSTEMPALETTEENTRIES", ("u", "uuup"))
    def syspal(m, dc, start, n, p):
        if p[0]:
            m.write(p[0], p[1], b"".join(bytes(m.colors[start + i]) + b"\0" for i in range(n)))
        return n

    @reg("GETCURSORPOS", ("v", "p"))
    def cursorpos(m, p):
        m.write(p[0], p[1], struct.pack("<hh", *m.cursor))

    @reg("SETCURSORPOS", ("v", "ii"))
    def setcursorpos(m, cx, cy):
        m.cursor = (cx, cy)

    @reg("SCREENTOCLIENT", ("v", "up"))
    def screentoclient(m, hwnd, p):
        pass                                    # the game window covers the screen

    h["GETDOUBLECLICKTIME"] = (lambda m: 500, ("u", ""))

    # logical palettes: realising a palette copies it to the "hardware" colours, animating changes both
    def read_entries(p, n, off=0):
        return [tuple(m.read(p[0], p[1] + off + 4 * i, 3)) for i in range(n)]

    @reg("CREATEPALETTE", ("u", "p"))
    def createpalette(m, p):
        _, n = struct.unpack("<HH", m.read(p[0], p[1], 4))
        hd = new_handle()
        m.palettes[hd] = read_entries(p, min(n, 256), 4)
        if sum(c != (0, 0, 0) for c in m.palettes[hd]) > 100:
            m.last_picture_palette = m.palettes[hd][:]
        m.note("pal", "CreatePalette %d -> %04x" % (n, hd))
        return hd

    @reg("SELECTPALETTE", ("u", "uuu"))
    def selectpalette(m, dc, pal, force):
        old, m.selected_pal = m.selected_pal, pal
        return old

    @reg("REALIZEPALETTE", ("u", "u"))
    def realize(m, dc):
        pal = m.palettes.get(m.selected_pal, [])
        m.colors[:len(pal)] = pal
        return len(pal)

    @reg("ANIMATEPALETTE", ("v", "uuup"))
    def animate(m, pal, start, n, p):
        new = read_entries(p, n)
        m.colors[start:start + n] = new
        if pal in m.palettes:
            m.palettes[pal][start:start + n] = new
            # A room change fades the palette in with this call: the last full palette is the room's picture palette
            if sum(c != (0, 0, 0) for c in m.palettes[pal]) > 100:
                m.last_picture_palette = m.palettes[pal][:]

    # the colour table of the off-screen bitmap: it does not change what the screen palette shows
    h["WinGSetDIBColorTable_inferred"] = (lambda m, dc, start, n, p: n, ("u", "uuup"))

    # the screen: what WinGBitBlt copies out of the selected bitmaps, and black PatBlt. No GDI text is drawn.
    @reg("SELECTOBJECT", ("u", "uu"))
    def selectobject(m, dc, obj):
        if obj not in m.bitmaps:
            return 1
        old, m.dc_bitmap[dc] = m.dc_bitmap.get(dc, 1), obj
        return old

    @reg("DELETEOBJECT", ("u", "u"))
    def deleteobject(m, obj):
        b = m.bitmaps.pop(obj, None)
        if b:
            m.global_free(b[0])
        m.palettes.pop(obj, None)
        return 1

    # Ghidra's inferred name says StretchBlt, but all 18 call sites push 16 bytes: it is the 8-argument WinGBitBlt
    @reg("WinGStretchBlt_inferred", ("u", "uiiiiuii"))
    def wingblt(m, dst, dx, dy, dw, dh, src, sx, sy):
        m.blits += 1
        b = m.bitmaps.get(m.dc_bitmap.get(src))
        if not b or dw <= 0 or dh <= 0:
            return 0
        sel, w, ht = b
        ox, oy = m.dc_origin.get(dst, (0, 0))
        dx, dy = dx + ox, dy + oy
        stride, rows = (w + 3) & ~3, abs(ht)
        base = m.blocks[sel][0]
        x0, x1 = max(dx, 0, dx - sx), min(dx + dw, 640, dx - sx + w)
        for y in range(max(dy, 0), min(dy + dh, 480)):
            row = sy + y - dy
            if 0 <= row < rows and x1 > x0:
                at = base + stride * (row if ht < 0 else rows - 1 - row) + sx + x0 - dx
                m.frame[y * 640 + x0:y * 640 + x1] = m.uc.mem_read(at, x1 - x0)
        return 1

    @reg("PATBLT", ("u", "uiiiil"))
    def patblt(m, dc, left, top, w, ht, rop):
        ox, oy = m.dc_origin.get(dc, (0, 0))
        left, top = left + ox, top + oy
        x0, x1 = max(left, 0), min(left + w, 640)
        if rop == 0x42 and dc not in m.dc_bitmap and x1 > x0:     # BLACKNESS on the window
            for y in range(max(top, 0), min(top + ht, 480)):
                m.frame[y * 640 + x0:y * 640 + x1] = bytes(x1 - x0)
        return 1

    # functions that write into the caller's memory must be real: a default would leave garbage there
    @reg("GETUPDATERECT", ("u", "upu"))
    def updaterect(m, hwnd, p, erase):
        if p[0]:
            m.write(p[0], p[1], bytes(8))
        return 0

    @reg("INTERSECTRECT", ("u", "ppp"))
    def intersect(m, dst, a, b):
        r1 = struct.unpack("<hhhh", m.read(a[0], a[1], 8))
        r2 = struct.unpack("<hhhh", m.read(b[0], b[1], 8))
        l, t = max(r1[0], r2[0]), max(r1[1], r2[1])
        r, bt = min(r1[2], r2[2]), min(r1[3], r2[3])
        ok = l < r and t < bt
        m.write(dst[0], dst[1], struct.pack("<hhhh", *((l, t, r, bt) if ok else (0, 0, 0, 0))))
        return int(ok)

    @reg("GETSYSTEMPALETTEENTRIES", ("u", "uuup"))
    def syspal(m, dc, start, n, p):
        if p[0]:
            m.write(p[0], p[1], b"".join(bytes(m.colors[start + i]) + b"\0" for i in range(n)))
        return n

    @reg("GETCURSORPOS", ("v", "p"))
    def cursorpos(m, p):
        m.write(p[0], p[1], struct.pack("<hh", *m.cursor))

    @reg("SETCURSORPOS", ("v", "ii"))
    def setcursorpos(m, cx, cy):
        m.cursor = (cx, cy)

    @reg("SCREENTOCLIENT", ("v", "up"))
    def screentoclient(m, hwnd, p):
        pass                                    # the game window covers the screen

    h["GETDOUBLECLICKTIME"] = (lambda m: 500, ("u", ""))

    # logical palettes: realising a palette copies it to the "hardware" colours, animating changes both
    def read_entries(p, n, off=0):
        return [tuple(m.read(p[0], p[1] + off + 4 * i, 3)) for i in range(n)]

    @reg("CREATEPALETTE", ("u", "p"))
    def createpalette(m, p):
        _, n = struct.unpack("<HH", m.read(p[0], p[1], 4))
        hd = new_handle()
        m.palettes[hd] = read_entries(p, min(n, 256), 4)
        if sum(c != (0, 0, 0) for c in m.palettes[hd]) > 100:
            m.last_picture_palette = m.palettes[hd][:]
        m.note("pal", "CreatePalette %d -> %04x" % (n, hd))
        return hd

    @reg("SELECTPALETTE", ("u", "uuu"))
    def selectpalette(m, dc, pal, force):
        old, m.selected_pal = m.selected_pal, pal
        return old

    @reg("REALIZEPALETTE", ("u", "u"))
    def realize(m, dc):
        pal = m.palettes.get(m.selected_pal, [])
        m.colors[:len(pal)] = pal
        return len(pal)

    @reg("ANIMATEPALETTE", ("v", "uuup"))
    def animate(m, pal, start, n, p):
        new = read_entries(p, n)
        m.colors[start:start + n] = new
        if pal in m.palettes:
            m.palettes[pal][start:start + n] = new
            # A room change fades the palette in with this call: the last full palette is the room's picture palette
            if sum(c != (0, 0, 0) for c in m.palettes[pal]) > 100:
                m.last_picture_palette = m.palettes[pal][:]

    @reg("MESSAGEBOX", ("i", "uppu"))
    def msgbox(m, hwnd, text, title, flags):
        m.note("box", "%r %r flags %04x" % (cstr(title), cstr(text), flags))
        return 6 if flags & 0xF in (3, 4) else 1

    @reg("TEXTOUT", ("u", "uiipi"))
    def textout(m, dc, tx, ty, text, count):
        m.note("text", "TextOut %d,%d %r" % (tx, ty, m.read(text[0], text[1], count).decode("latin1")))
        return 1

    @reg("DRAWTEXT", ("i", "upipu"))
    def drawtext(m, dc, text, count, rect, fmt):
        left, top, right, bottom = struct.unpack("<hhhh", m.read(rect[0], rect[1], 8))
        string = cstr(text) if count == -1 else m.read(text[0], text[1], count).decode("latin1")
        m.note("text", "DrawText %d,%d,%d,%d fmt %04x %r" % (left, top, right, bottom, fmt, string))
        return 10

    @reg("OUTPUTDEBUGSTRING", ("v", "p"))
    def ods(m, p):
        m.note("debug", cstr(p))

    # wsprintf is cdecl with a variable argument list: read the arguments from the stack, leave them there
    @reg("_WSPRINTF", ("v", ""))
    def wsprintf(m):
        pos = (m.uc.reg_read(x.UC_X86_REG_ESP) & 0xFFFF) + 4     # past the far return address

        def take(n):
            nonlocal pos
            v = m.read(m.dgroup, pos, n)
            pos += n
            return v

        def far():
            off, seg = struct.unpack("<HH", take(4))
            return (seg, off)
        out = far()
        fmt = cstr(far())
        import re as _re

        def one(mo):
            flags, long_, conv = mo.group(1), mo.group(2), mo.group(3)
            if conv == "%":
                return "%"
            if conv == "s":
                return ("%" + flags + "s") % cstr(far())
            if conv == "c":
                return chr(take(2)[0])
            v = int.from_bytes(take(4 if long_ else 2), "little", signed=conv in "di")
            return ("%" + flags + ("d" if conv in "diu" else conv)) % v
        text = _re.sub(r"%([-#0]*\d*(?:\.\d+)?)(l?)([diuxXsc%])", one, fmt).encode("latin1")
        m.write(out[0], out[1], text + b"\0")
        m.uc.reg_write(x.UC_X86_REG_EAX, len(text))

    # ---- windows, messages, timers
    @reg("REGISTERCLASS", ("u", "p"))
    def regclass(m, p):
        style, off, seg = struct.unpack("<HHH", m.read(p[0], p[1], 6))
        noff, nseg = struct.unpack("<HH", m.read(p[0], p[1] + 22, 4))
        name = cstr((nseg, noff)).lower() if nseg else "#%d" % noff
        m.wndclass[name] = (seg, off)
        m.note("win", "RegisterClass %s proc %04x:%04x" % (name, seg, off))
        return 1

    @reg("CREATEWINDOW", ("u", "pplii" + "iiuuup"))
    def createwindow(m, *a):
        cls = cstr(a[0]).lower()
        hwnd = new_handle()
        if cls in m.wndclass:
            m.windows[hwnd] = m.wndclass[cls]
            m.note("win", "CreateWindow %s -> %04x" % (cls, hwnd))
            cs = m.global_alloc(64)
            m.send(hwnd, WM_CREATE, 0, cs << 16)
        return hwnd

    @reg("SHOWWINDOW", ("u", "ui"))
    def showwindow(m, hwnd, cmd):
        m.queue.append((hwnd, WM_ACTIVATE, 1, 0))
        m.queue.append((hwnd, WM_PAINT, 0, 0))
        return 0

    @reg("BEGINPAINT", ("u", "up"))
    def beginpaint(m, hwnd, ps):
        hdc = window_dc(m, hwnd)
        m.write(ps[0], ps[1], struct.pack("<HHhhhh", hdc, 1, 0, 0, 640, 480) + b"\0" * 20)
        return hdc

    @reg("DEFWINDOWPROC", ("l", "uuul"))
    def defproc(m, hwnd, msg, wp, lp):
        return 0

    @reg("SENDMESSAGE", ("l", "uuul"))
    def sendmessage(m, hwnd, msg, wp, lp):
        return m.send(hwnd, msg, wp, lp)

    @reg("POSTMESSAGE", ("u", "uuul"))
    def postmessage(m, hwnd, msg, wp, lp):
        m.queue.append((hwnd, msg, wp, lp))
        return 1

    @reg("POSTQUITMESSAGE", ("v", "i"))
    def postquit(m, code):
        m.queue.append((0, WM_QUIT, code, 0))

    @reg("SETTIMER", ("u", "uuup"))
    def settimer(m, hwnd, tid, ms, proc):
        tid = tid or new_handle()
        m.timers[(hwnd, tid)] = [max(ms, 55), m.clock + max(ms, 55), proc]
        m.note("timer", "SetTimer id %d every %d ms proc %04x:%04x" % (tid, ms, proc[0], proc[1]))
        return tid

    if "KILLTIMER" in m.import_names.values():
        h["KILLTIMER"] = (lambda m, hwnd, tid: int(bool(m.timers.pop((hwnd, tid), None))), ("u", "uu"))

    h["GETTICKCOUNT"] = (lambda m: tick(), ("l", ""))
    h["TIMEGETTIME"] = (lambda m: tick(), ("l", ""))

    def tick():
        m.clock += 1            # busy waits on the clock must end
        return m.clock

    def next_message():
        while True:
            if not m.queue and m.clicks and m.ticks >= m.clicks[0][0]:
                _, cx, cy = m.clicks.pop(0)
                hwnd = next(iter(m.windows))
                m.cursor = (cx, cy)
                lp = cy << 16 | cx
                m.note("input", "click %d,%d" % (cx, cy))
                m.queue.extend([(hwnd, 0x200, 0, lp), (hwnd, 0x201, 1, lp), (hwnd, 0x202, 0, lp)])
            if m.queue:
                return m.queue.popleft()
            due = sorted((t[1], key) for key, t in m.timers.items())
            events = sorted(m.later)
            if events and (not due or events[0][0] <= due[0][0]):
                m.later.remove(events[0])
                m.clock = max(m.clock, events[0][0])
                return events[0][1]
            if not due:
                raise Stop("waiting for a message with no timer and nothing queued")
            when, key = due[0]
            m.clock = max(m.clock, when)
            t = m.timers[key]
            t[1] = m.clock + t[0]
            m.ticks += 1
            if m.ticks > m.max_ticks:
                raise Stop("reached %d timer ticks" % m.max_ticks)
            m.scripted_tick()
            if t[2][0]:
                m.callback(t[2], [(key[0], 2), (WM_TIMER, 2), (key[1], 2), (m.clock, 4)])
                continue
            return (key[0], WM_TIMER, key[1], 0)

    @reg("GETMESSAGE", ("u", "puuu"))
    def getmessage(m, pmsg, hwnd, lo, hi):
        msg = next_message()
        m.write(pmsg[0], pmsg[1], struct.pack("<HHHIIHH", msg[0], msg[1], msg[2], msg[3] & 0xFFFFFFFF, m.clock, 0, 0))
        return 0 if msg[1] == WM_QUIT else 1

    @reg("DISPATCHMESSAGE", ("l", "p"))
    def dispatch(m, pmsg):
        hwnd, msg, wp, lp = struct.unpack("<HHHI", m.read(pmsg[0], pmsg[1], 10))
        return m.send(hwnd, msg, wp, lp)

    # ---- the modal dialog with its list box (the conversation window is the only one modelled: ds2dialog)
    LB = 0x400                                      # list box messages are WM_USER + n in Win16

    def listbox(msg, wp, lp):
        box = m.listbox
        n = msg - LB
        if n in (1, 2):                             # ADDSTRING, INSERTSTRING
            text = cstr((lp >> 16, lp & 0xFFFF))
            at = len(box["items"]) if n == 1 or wp == 0xFFFF else min(wp, len(box["items"]))
            box["items"].insert(at, [text, 0])
            return at
        if n == 3:
            if wp < len(box["items"]):
                del box["items"][wp]
            return len(box["items"])
        if n == 5:                                  # RESETCONTENT
            box.update(items=[], sel=-1, top=0)
            return 0
        if n == 7:                                  # SETCURSEL
            box["sel"] = wp if wp < len(box["items"]) else -1
            return box["sel"]
        if n == 9:
            return box["sel"]
        if n == 10:                                 # GETTEXT
            if wp >= len(box["items"]):
                return -1
            data = box["items"][wp][0].encode("latin1")
            m.write(lp >> 16, lp & 0xFFFF, data + b"\0")
            return len(data)
        if n == 12:
            return len(box["items"])
        if n == 15:
            return box["top"]
        if n == 24:
            box["top"] = wp
            return 0
        if n == 26:
            return box["items"][wp][1] if wp < len(box["items"]) else -1
        if n == 27:
            if wp < len(box["items"]):
                box["items"][wp][1] = lp
            return 0
        if msg in (0xB, 0x104, 0x105):              # redraw on/off, the menu key the dialog posts to start up
            return 0
        m.defaulted["listbox message %04x" % msg] += 1
        return 0

    @reg("DIALOGBOX", ("i", "upup"))
    def dialogbox(m, inst, template, parent, proc):
        name = cstr(template) if template[0] else "#%d" % template[1]
        if name.lower() != "ds2dialog":
            raise Stop("DialogBox %s proc %04x:%04x not modelled" % (name, proc[0], proc[1]))
        hwnd, box = new_handle(), new_handle()
        m.listbox = {"items": [], "sel": -1, "top": 0, "hwnd": box}
        dlg = {"hwnd": hwnd, "done": False, "result": 0, "idle_since": None}
        m.dialogs.append(dlg)
        m.windows[hwnd] = proc
        m.natives[box] = listbox
        m.note("dialog", "open %s" % name)
        m.send(hwnd, WM_INITDIALOG, 0, 0)
        while not dlg["done"]:
            waiting = not m.queue and not struct.unpack("<H", m.read(m.dgroup, 0x1DB6, 2))[0]   # no reply running
            if not waiting:
                dlg["idle_since"] = None
            elif dlg["idle_since"] is None:
                dlg["idle_since"] = m.ticks
            elif m.ticks - dlg["idle_since"] >= 12:  # the player takes about a second
                choices = [t for t, _ in m.listbox["items"]]
                m.note("choice", " | ".join("%d:%s" % (i, t) for i, t in enumerate(choices)))
                if not m.choices:
                    raise Stop("waiting for a conversation choice among %d: %s" % (len(choices), choices))
                pick = m.choices.pop(0)
                if pick >= len(choices):
                    raise Stop("--choose %d but there are %d choices" % (pick, len(choices)))
                m.note("choice", "picked %d" % pick)
                m.listbox["sel"] = pick
                m.queue.append((hwnd, WM_COMMAND, 0x2BD, 2 << 16))     # what a click on the list sends on
                dlg["idle_since"] = None
            msg = next_message()
            m.send(msg[0], msg[1], msg[2], msg[3])
        m.dialogs.pop()
        del m.windows[hwnd], m.natives[box]
        m.note("dialog", "closed")
        m.queue.append((parent, WM_PAINT, 0, 0))    # Windows has the parent repaint what the dialog covered
        return dlg["result"]

    @reg("ENDDIALOG", ("v", "ui"))
    def enddialog(m, hwnd, result):
        for d in m.dialogs:
            if d["hwnd"] == hwnd:
                d["done"], d["result"] = True, result

    h["GETDLGITEM"] = (lambda m, hwnd, i: m.listbox["hwnd"], ("u", "ui"))
    h["SENDDLGITEMMESSAGE"] = (lambda m, hwnd, i, msg, wp, lp: m.send(m.listbox["hwnd"], msg, wp, lp) & 0xFFFFFFFF, ("l", "uiuul"))
    @reg("MOVEWINDOW", ("u", "uiiiiu"))
    def movewindow(m, hwnd, left, top, w, ht, repaint):
        m.origin[hwnd] = (left, top)      # the conversation window goes to the bottom strip (1068:006c)
        return 1

    # ---- sound and video (MCI): logged; a video lasts as long as its AVI header says, music never ends (assumption)
    def avi_ms(name):
        path = m.path_for(name)
        if not path:
            return 100
        head = open(path, "rb").read(4096)
        i = head.find(b"avih")
        if i < 0:
            return 100
        usec, = struct.unpack_from("<I", head, i + 8)
        frames, = struct.unpack_from("<I", head, i + 8 + 16)
        return usec * frames // 1000

    @reg("MCIGETDEVICEID", ("u", "p"))
    def deviceid(m, name):
        return 2 if cstr(name).lower() == "vfw" else 1

    @reg("MCISENDSTRING", ("l", "ppuu"))
    def mcistring(m, cmd, ret, size, hwnd):
        text = cstr(cmd)
        low = text.lower()
        m.note("mci", text)
        answer = "0"
        if low.startswith("open avivideo!"):
            m.video = [avi_ms(text.split("!", 1)[1].split()[0]), 0, 0]      # length, start, end
        elif low.startswith("play vfw"):
            m.video[1], m.video[2] = m.clock, m.clock + m.video[0]
            m.note("mci", "video lasts %d ms" % m.video[0])
            if low.split()[-1] == "wait":
                m.clock = m.video[2]
            elif "notify" in low:
                target = hwnd if hwnd in m.windows else next(iter(m.windows))
                m.later.append((m.video[2], (target, MM_MCINOTIFY, 1, 2)))
        elif low.startswith("stop vfw") or low.startswith("close vfw"):
            m.video[2] = min(m.video[2], m.clock)
        elif low == "status vfw length":
            answer = str(m.video[0])
        elif low == "status vfw position":
            answer = str(min(m.clock, m.video[2]) - m.video[1])
        if ret[0] and size:
            m.write(ret[0], ret[1], answer.encode()[:size - 1] + b"\0")
        return 0

    @reg("MCISENDCOMMAND", ("l", "uull"))
    def mcicommand(m, dev, msg, flags, param):
        if msg == 0x814:                    # MCI_STATUS: answer the "mode" item (525 stopped, 526 playing)
            seg, off = param >> 16, param & 0xFFFF
            mode = (526 if m.clock < m.video[2] else 525) if dev == 2 else 526
            m.write(seg, off + 4, struct.pack("<I", mode))
        else:
            m.note("mci", "command %04x flags %08x device %d" % (msg, flags, dev))
        return 0

    # ---- WaveMix
    @reg("WaveMixConfigureInit_inferred", ("u", "p"))
    def wmconf(m, p):
        return new_handle()

    @reg("WaveMixOpenWave_inferred", ("p", "upul"))
    def wmopen(m, sess, name, inst, flags):
        label = cstr(name) if name[0] else "#%d" % name[1]
        m.note("wave", "open %s" % label)
        ptr = (m.global_alloc(64), 0)
        m.wavenames[ptr] = label
        return ptr

    for name, sig in (("WaveMixActivate_inferred", "uu"), ("WaveMixOpenChannel_inferred", "uil"),
                      ("WaveMixFlushChannel_inferred", "uil"), ("WaveMixFreeWave_inferred", "up"),
                      ("WaveMixCloseSession_inferred", "u")):
        h[name] = (lambda m, *a: 0, ("i", sig))
    @reg("WaveMixPlay_inferred", ("i", "p"))
    def wmplay(m, p):
        # MIXPLAYPARAMS: size, session, far pointer to the wave (offset, then selector), notify window, flags, loops
        off, sel = struct.unpack("<HH", m.read(p[0], p[1] + 4, 4))
        name = m.wavenames.get((sel, off)) or m.wavenames.get((off, sel)) or "?%04x:%04x" % (sel, off)
        m.note("wave", "play %s" % name)
        return 0
    h["Ordinal_12"] = (lambda m: 0, ("v", ""))

    # ---- everything else in the signature report: default value, counted
    for line in open(os.path.join(RE, "win16-signatures-report.tsv")):
        p = line.rstrip("\n").split("\t")
        if len(p) < 3 or "(" not in p[2]:
            continue
        if p[1] in h:          # check our argument list against the report (argument sizes must agree)
            decl = p[2].split()[-1]
            theirs = decl[2:-1].replace(",", "").replace(" ", "").replace("b", "u")   # Pascal bytes take a word
            ours = h[p[1]][1][1]
            size = {"u": 2, "i": 2, "l": 4, "p": 4}
            if theirs != ours and [size.get(c) for c in theirs] != [size[c] for c in ours]:
                print("SIGNATURE MISMATCH %s: ours %s, report %s" % (p[1], ours, theirs))
            continue
        name, decl = p[1], p[2].split()[-1]
        ret, args = decl[0], decl[2:-1].replace(",", "").replace(" ", "")
        if ret not in "vuilp" or any(c not in "uilp" for c in args):
            continue

        def dflt(m, *a, _n=name, _r=ret):
            m.defaulted[_n] += 1
            return {"u": 1, "i": 1, "l": 0, "p": (0, 0), "v": None}[_r]
        h[name] = (dflt, (ret, args))


def main():
    ticks = int(sys.argv[sys.argv.index("--ticks") + 1]) if "--ticks" in sys.argv else 20
    m = Headless(ticks=ticks, verbose="-v" in sys.argv)
    for i, a in enumerate(sys.argv):
        if a == "--choose":         # --choose N: pick the N-th line offered, repeatable, in order
            m.choices.append(int(sys.argv[i + 1]))
        if a == "--do":             # --do go:X:Y | use:X:Y | look:X:Y, repeatable, in order
            verb, cx, cy = sys.argv[i + 1].split(":")
            m.script.append((verb, int(cx), int(cy)))
        if a == "--click":          # --click TICK:X:Y, repeatable
            m.clicks.append(tuple(int(v) for v in sys.argv[i + 1].split(":")))
    try:
        m.start()
        print("returned from the entry point")
    except Stop as e:
        print("STOP:", e)
    except ne_unicorn.ImportCalled as e:
        print("MISSING IMPORT:", e.args, getattr(e, "name", ""))
    except Exception as e:
        uc = m.uc
        print("ERROR: %s: %s at %04x:%04x" % (type(e).__name__, e, uc.reg_read(x.UC_X86_REG_CS), uc.reg_read(x.UC_X86_REG_EIP)))
        for r in ("EAX", "EBX", "ECX", "EDX", "ESI", "EDI", "DS", "ES"):
            v = uc.reg_read(getattr(x, "UC_X86_REG_" + r))
            print("  %s=%x%s" % (r, v, " base %x" % m.sel_base(v) if r in ("DS", "ES") else ""))
    print("ticks %d, virtual clock %d ms, last import %s" % (
        m.ticks, m.clock, m.import_names.get(m.last_import, m.last_import)))
    print("defaulted imports:", dict(m.defaulted))
    print("screen blits %d" % m.blits)
    m.screenshot(os.path.join(OUT, "screen.png"))
    json.dump(m.checkpoints, open(os.path.join(OUT, "checkpoints.json"), "w"), indent=1, ensure_ascii=False)
    before = {}
    for c in m.checkpoints:
        changed = {k: v for k, v in c["values"].items() if before and before.get(k) != v}
        before = c["values"]
        print("checkpoint %-14s tick %5d room %d mike %d,%d facing %d changed %s" % (
            c["after"], c["tick"], c["mode"], c["mike_x"], c["mike_y"], c["facing"], changed or "-"))
    print("state:", m.state())
    ran = m.executed_functions()
    path = os.path.join(RE, "reachability.json")
    if os.path.exists(path):
        dead = {r["addr"] for r in json.load(open(path))["rows"] if not r["reachable"]}
        print("functions executed %d; of them marked dead by reachability.py: %s" % (len(ran), sorted(ran & dead) or "none"))
    json.dump(sorted(ran), open(os.path.join(OUT, "executed.json"), "w"))
    for t, k, s in m.log[-25:]:
        print("  [%4d] %-6s %s" % (t, k, s))
    return m


if __name__ == "__main__":
    main()
