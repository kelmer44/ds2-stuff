#!/usr/bin/env python3
"""Run routines of DARK0001.EXE (16-bit NE, some segments USE32) in Unicorn, in protected mode.

Not engine code. Reference tool for the reverse engineering (see re/README.md).

Model
- Every NE segment N gets the Ghidra selector 0x1000 + 8*(N-1), which is a GDT index (selector >> 3),
  so relocated far pointers in the code are used exactly as they are in the file.
- Segment data is loaded at its own linear base; the descriptor has base/limit/type/D-bit from the
  segment table (flag 0x0001 = data, flag 0x2000 = USE32; the second bit is what the contracts found).
- Internal relocations are applied. Imports (KERNEL, USER, ...) point into a stub segment; running
  into one raises ImportCalled(module, ordinal) so a test must model it explicitly.
- Calls go through Machine.call_far(), which builds a far-call frame and returns eax/edx.

Usage as a library:
    m = Machine()
    m.write(sel, off, data); m.read(sel, off, n)
    eax = m.call_far(0x10b8, 0x0368, [(budget, 2), (src_off, 2), ...], pop=12)
"""
import struct

import unicorn
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn import x86_const as x

EXE = "/Users/gabriel/Desktop/ags/DARKSEED2/DARK0001.EXE"

GDT_LIN = 0x1000
SEG_LIN0 = 0x400000        # linear base of NE segment 1
SEG_STRIDE = 0x20000       # 128 KB per segment (64 KB data + room for min alloc)
STUB_SEL = 0x2000          # code stub segment (return address + import thunks)
STUB_LIN = 0x300000
STUB_RET = 0x0000          # the "return to the harness" address inside the stub segment
STUB_IMPORT0 = 0x0100      # import thunks: 8 bytes apart
SCRATCH_SEL = 0x2008       # flat read/write data segment over the whole scratch area
SCRATCH_LIN = 0x800000
SCRATCH_SIZE = 0x400000
MEM_END = 0xD00000
GDT_LIMIT_SEL = 0x2000     # selectors below this are inside the 1024-entry GDT


# KERNEL data imports: the "offset" the loader patches in is the value itself
DATA_IMPORTS = {"__AHINCR": 8, "__AHSHIFT": 3, "__WINFLAGS": 0x0013}
# ordinals that must come out right when Ghidra's name list is zipped with the ordinals (sanity check)
KNOWN_ORDINALS = {("KERNEL", 3): "GETVERSION", ("KERNEL", 15): "GLOBALALLOC", ("KERNEL", 18): "GLOBALLOCK",
                  ("KERNEL", 81): "_LCLOSE", ("KERNEL", 82): "_LREAD", ("KERNEL", 84): "_LLSEEK",
                  ("KERNEL", 85): "_LOPEN", ("KERNEL", 102): "DOS3CALL"}
IMPORTS_TSV = "/Users/gabriel/Desktop/source/ds2-stuff/re/export/imports.tsv"


class ImportCalled(Exception):
    def __init__(self, module, ordinal, name=None):
        Exception.__init__(self, "import %s.%s called" % (module, name or ordinal))
        self.module, self.ordinal, self.name = module, ordinal, name


def sel_of(n):
    return 0x1000 + 8 * (n - 1)


def descriptor(base, limit, code, d32, dpl=0, gran=False):
    """8-byte GDT entry. limit is the last valid byte offset (byte granularity, < 1 MB)."""
    access = 0x80 | (dpl << 5) | 0x10 | (0x0A if code else 0x02)  # present, S=1, code r/x or data r/w
    flags = (0x4 if d32 else 0x0) | (0x8 if gran else 0)
    return struct.pack("<HHBBBB", limit & 0xFFFF, base & 0xFFFF, (base >> 16) & 0xFF, access,
                       ((limit >> 16) & 0xF) | (flags << 4), (base >> 24) & 0xFF)


class NE:
    def __init__(self, path=EXE):
        d = self.data = open(path, "rb").read()
        ne = self.ne = struct.unpack_from("<I", d, 0x3C)[0]
        assert d[ne:ne + 2] == b"NE"
        (self.nseg,) = struct.unpack_from("<H", d, ne + 0x1C)
        (self.nmod,) = struct.unpack_from("<H", d, ne + 0x1E)
        (segtab,) = struct.unpack_from("<H", d, ne + 0x22)
        (modtab,) = struct.unpack_from("<H", d, ne + 0x28)
        (imptab,) = struct.unpack_from("<H", d, ne + 0x2A)
        (enttab,) = struct.unpack_from("<H", d, ne + 0x04)
        (shift,) = struct.unpack_from("<H", d, ne + 0x32)
        (self.autodata,) = struct.unpack_from("<H", d, ne + 0x0E)
        self.ip, self.cs, self.sp, self.ss = struct.unpack_from("<HHHH", d, ne + 0x14)
        self.segs = []
        for i in range(self.nseg):
            sector, length, flags, minalloc = struct.unpack_from("<HHHH", d, ne + segtab + i * 8)
            self.segs.append({"n": i + 1, "sel": sel_of(i + 1), "file": sector << shift if sector else 0,
                              "len": length or 0x10000, "flags": flags,
                              "min": minalloc or 0x10000, "sector": sector})
        # module reference names
        self.modules = []
        for i in range(self.nmod):
            (o,) = struct.unpack_from("<H", d, ne + modtab + 2 * i)
            p = ne + imptab + o
            self.modules.append(d[p + 1:p + 1 + d[p]].decode("ascii"))
        # entry table
        self.entries = {}
        p = ne + enttab
        ordinal = 1
        while d[p]:
            count, ind = d[p], d[p + 1]
            p += 2
            for _ in range(count):
                if ind == 0:
                    pass
                elif ind == 0xFF:
                    self.entries[ordinal] = (d[p + 3], struct.unpack_from("<H", d, p + 4)[0])
                    p += 6
                elif ind == 0xFE:
                    p += 3
                else:
                    self.entries[ordinal] = (ind, struct.unpack_from("<H", d, p + 1)[0])
                    p += 3
                ordinal += 1

    def seg_bytes(self, s):
        if not s["sector"]:
            return b""
        return self.data[s["file"]:s["file"] + (s["len"] if s["len"] != 0x10000 or s["sector"] else 0)]

    def relocs(self, s):
        if not (s["flags"] & 0x100) or not s["sector"]:
            return []
        p = s["file"] + s["len"]
        (n,) = struct.unpack_from("<H", self.data, p)
        out = []
        for i in range(n):
            st, fl, off, t1, t2 = struct.unpack_from("<BBHHH", self.data, p + 2 + 8 * i)
            out.append((st, fl, off, t1, t2))
        return out


class Machine:
    def __init__(self, exe=EXE, trace_imports=False):
        self.ne = NE(exe)
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        self.imports = {}       # stub offset -> (module, ordinal)
        self.import_handlers = {}  # (module, ordinal) -> callable(machine) -> (retval, pop_bytes)
        self.last_import = None
        self._map()
        self._load_segments()
        self._setup_cpu()

    # ---- memory
    def _map(self):
        uc = self.uc
        uc.mem_map(0, MEM_END)

    def sel_base(self, sel):
        d = bytes(self.uc.mem_read(GDT_LIN + (sel & ~7), 8))
        return d[2] | (d[3] << 8) | (d[4] << 16) | (d[7] << 24)

    def lin(self, sel, off):
        return self.sel_base(sel) + off

    def write(self, sel, off, data):
        self.uc.mem_write(self.lin(sel, off), bytes(data))

    def read(self, sel, off, n):
        return bytes(self.uc.mem_read(self.lin(sel, off), n))

    # ---- loading
    def _load_segments(self):
        ne = self.ne
        gdt = bytearray(8 * 0x400)
        self.reloc_log = []
        for s in ne.segs:
            idx = s["sel"] >> 3
            data = s["flags"] & 1
            code = not data
            d32 = bool(s["flags"] & 0x2000)
            size = max(s["min"], s["len"])
            lim = min(size, 0x10000) - 1 if not d32 else max(size, 1) - 1
            base = SEG_LIN0 + (s["n"] - 1) * SEG_STRIDE
            gdt[idx * 8:idx * 8 + 8] = descriptor(base, lim, code, d32)
            raw = ne.seg_bytes(s)
            self.uc.mem_write(base, raw)
        # stub code segment (16-bit), flat scratch data segment
        gdt[(STUB_SEL >> 3) * 8:(STUB_SEL >> 3) * 8 + 8] = descriptor(STUB_LIN, 0xFFFF, True, False)
        gdt[(SCRATCH_SEL >> 3) * 8:(SCRATCH_SEL >> 3) * 8 + 8] = descriptor(
            SCRATCH_LIN, (SCRATCH_SIZE >> 12) - 1, False, True, gran=True)
        self.uc.mem_write(GDT_LIN, bytes(gdt))
        self.gdt_limit = len(gdt) - 1
        # return stub: a single "nop" the code hook watches for
        self.uc.mem_write(STUB_LIN + STUB_RET, b"\x90" * 8)
        self._name_imports()
        self._apply_relocs()

    def _name_imports(self):
        """Ghidra lists the imports module by module in ascending ordinal order: zip them with the ordinals
        found in the relocations. Counts must agree and the known ordinals must come out right."""
        want = {}
        for s in self.ne.segs:
            for (st, fl, off, t1, t2) in self.ne.relocs(s):
                if (fl & 3) == 1:
                    want.setdefault(self.ne.modules[t1 - 1], set()).add(t2)
        names = {}
        for line in open(IMPORTS_TSV).read().splitlines()[1:]:
            mod, nm, _ = line.split("\t")
            names.setdefault(mod, []).append(nm)
        self.import_names = {}
        for mod, ords in want.items():
            lst = names.get(mod, [])
            assert len(lst) == len(ords), (mod, len(lst), len(ords))
            for o, nm in zip(sorted(ords), lst):
                self.import_names[(mod, o)] = nm
        for k, nm in KNOWN_ORDINALS.items():
            assert self.import_names.get(k) == nm, (k, self.import_names.get(k), nm)

    def _import_thunk(self, module, ordinal):
        for off, mo in self.imports.items():
            if mo == (module, ordinal):
                return off
        off = STUB_IMPORT0 + 8 * len(self.imports)
        self.imports[off] = (module, ordinal)
        self.uc.mem_write(STUB_LIN + off, b"\xcb\x90\x90\x90\x90\x90\x90\x90")  # retf, never really run
        return off

    def _apply_relocs(self):
        ne = self.ne
        for s in ne.segs:
            base = SEG_LIN0 + (s["n"] - 1) * SEG_STRIDE
            for (st, fl, off, t1, t2) in ne.relocs(s):
                kind = fl & 3
                additive = bool(fl & 4)
                if kind == 0:   # internal reference
                    if t1 == 0xFF:
                        tn, toff = ne.entries[t2]
                    else:
                        tn, toff = t1, t2
                    tsel = sel_of(tn)
                elif kind == 1:  # import by ordinal
                    mod = ne.modules[t1 - 1]
                    nm = self.import_names[(mod, t2)]
                    if nm in DATA_IMPORTS:
                        toff, tsel = DATA_IMPORTS[nm], 0
                    else:
                        toff = self._import_thunk(mod, t2)
                        tsel = STUB_SEL
                elif kind == 2:  # import by name
                    mod = ne.modules[t1 - 1]
                    toff = self._import_thunk(mod, "name@%x" % t2)
                    tsel = STUB_SEL
                else:
                    continue  # OS fixups (FP emulation): skipped
                self._patch(base, s, off, st & 0xF, additive, tsel, toff)

    def _patch(self, base, s, off, st, additive, tsel, toff):
        uc = self.uc
        # follow the chain for non-additive fixups
        while True:
            if st == 2:     # 16-bit selector
                size, vals = 2, struct.pack("<H", tsel)
            elif st == 3:   # 16:16 pointer
                size, vals = 4, struct.pack("<HH", toff, tsel)
            elif st == 5:   # 16-bit offset
                size, vals = 2, struct.pack("<H", toff)
            elif st == 11:  # 16:32 pointer
                size, vals = 6, struct.pack("<IH", toff, tsel)
            elif st == 13:  # 32-bit offset
                size, vals = 4, struct.pack("<I", toff)
            elif st == 0:
                size, vals = 1, bytes([toff & 0xFF])
            else:
                raise NotImplementedError("relocation source type %d" % st)
            cur = bytes(uc.mem_read(base + off, size))
            nxt = struct.unpack_from("<H", cur, 0)[0] if size >= 2 else 0
            if additive:
                # add to the existing value: only the offset/selector words, as the loader does
                v = bytearray(vals)
                if st in (5,):
                    v = struct.pack("<H", (toff + struct.unpack("<H", cur)[0]) & 0xFFFF)
                elif st in (3, 11):
                    o = struct.unpack_from("<H" if st == 3 else "<I", cur, 0)[0]
                    v[0:2 if st == 3 else 4] = struct.pack("<H" if st == 3 else "<I", (toff + o) & (0xFFFF if st == 3 else 0xFFFFFFFF))
                elif st == 13:
                    v = struct.pack("<I", (toff + struct.unpack("<I", cur)[0]) & 0xFFFFFFFF)
                uc.mem_write(base + off, bytes(v))
                return
            uc.mem_write(base + off, vals)
            if nxt == 0xFFFF or size < 2:
                return
            off = nxt

    # ---- CPU
    def _setup_cpu(self):
        uc = self.uc
        uc.reg_write(x.UC_X86_REG_GDTR, (0, GDT_LIN, self.gdt_limit, 0))
        uc.reg_write(x.UC_X86_REG_CR0, uc.reg_read(x.UC_X86_REG_CR0) | 1)
        ds = sel_of(self.ne.autodata)
        self.dgroup = ds
        for r in (x.UC_X86_REG_DS, x.UC_X86_REG_ES, x.UC_X86_REG_SS):
            uc.reg_write(r, ds)
        uc.reg_write(x.UC_X86_REG_ESP, self.ne.sp or 0x2000)
        uc.reg_write(x.UC_X86_REG_FS, 0)
        uc.reg_write(x.UC_X86_REG_GS, 0)
        self.stub_base = STUB_LIN
        uc.hook_add(UC_HOOK_CODE, self._code_hook, begin=STUB_LIN, end=STUB_LIN + 0xFFFF)
        self.stop_reason = None

    def _code_hook(self, uc, addr, size, user):
        if STUB_LIN <= addr < STUB_LIN + 0x10000:
            off = addr - STUB_LIN
            if off == STUB_RET:
                self.stop_reason = "return"
                uc.emu_stop()
            elif off in self.imports:
                self.stop_reason = "import"
                self.last_import = self.imports[off]
                uc.emu_stop()

    # ---- dynamic memory: Win16 global blocks become descriptors in the free part of the GDT
    HEAP_LIN = SCRATCH_LIN + 0x300000
    HEAP_END = SCRATCH_LIN + 0x400000

    def global_alloc(self, size):
        """Returns the selector of a new block. Blocks over 64 KB get consecutive selectors 8 apart
        (the Win16 'huge pointer' scheme: __AHINCR = 8), each covering 64 KB."""
        if not hasattr(self, "_heap_next"):
            self._heap_next = self.HEAP_LIN
            self._sel_next = 0x1100
            self.blocks = {}
        size = max(size, 1)
        base = self._heap_next
        self._heap_next = (base + size + 0xFFFF) & ~0xFFFF
        assert self._heap_next <= self.HEAP_END, "scratch heap exhausted"
        n = (size + 0xFFFF) >> 16
        sel = self._sel_next
        assert sel + 8 * n < GDT_LIMIT_SEL
        for k in range(n):
            part = min(0x10000, size - k * 0x10000)
            self.uc.mem_write(GDT_LIN + sel + 8 * k, descriptor(base + k * 0x10000, part - 1, False, False))
        self._sel_next += 8 * n
        self.blocks[sel] = (base, size)
        return sel

    def global_free(self, sel):
        self.blocks.pop(sel, None)

    # ---- calling
    def _pushed_return(self, esp):
        """Return address of an import call at SS:esp. 16-bit callers push IP, CS (2 bytes each);
        32-bit callers push EIP, CS (4 bytes each). A zero word where a 16-bit CS would be means 32-bit."""
        b = self.read(self.dgroup, esp, 8)
        ip16, cs16 = struct.unpack_from("<HH", b, 0)
        if cs16 == 0:   # high half of a 32-bit EIP is zero for small offsets: 32-bit frame
            eip, cs = struct.unpack_from("<II", b, 0)
            return eip, cs & 0xFFFF, 8
        return ip16, cs16, 4

    def _handle_import(self):
        uc = self.uc
        key = self.last_import
        name = self.import_names.get(key, "ordinal %s" % key[1])
        handler = self.import_handlers.get(name)
        if handler is None:
            raise ImportCalled(key[0], key[1], name)
        fn, sig = handler
        esp = uc.reg_read(x.UC_X86_REG_ESP) & 0xFFFF
        ret_off, ret_cs, retsz = self._pushed_return(esp)
        rets, argtypes = sig
        size = {"u": 2, "i": 2, "l": 4, "p": 4}
        total = sum(size[t] for t in argtypes)
        args = []
        pos = esp + retsz + total
        for t in argtypes:       # Pascal: first argument was pushed first, so it sits highest
            pos -= size[t]
            raw = self.read(self.dgroup, pos, size[t])
            if t in "ui":
                v = int.from_bytes(raw, "little")
                args.append(v - 0x10000 if t == "i" and v >= 0x8000 else v)
            elif t == "l":
                args.append(int.from_bytes(raw, "little"))
            else:
                off, sel = struct.unpack("<HH", raw)
                args.append((sel, off))
        ret = fn(self, *args)
        uc.reg_write(x.UC_X86_REG_ESP, (esp + retsz + total) & 0xFFFF)
        if rets in "ui":
            uc.reg_write(x.UC_X86_REG_EAX, (ret or 0) & 0xFFFF)
        elif rets == "l":
            uc.reg_write(x.UC_X86_REG_EAX, (ret or 0) & 0xFFFF)
            uc.reg_write(x.UC_X86_REG_EDX, ((ret or 0) >> 16) & 0xFFFF)
        elif rets == "p":
            sel, off = ret if ret else (0, 0)
            uc.reg_write(x.UC_X86_REG_EAX, off)
            uc.reg_write(x.UC_X86_REG_EDX, sel)
        uc.reg_write(x.UC_X86_REG_CS, ret_cs)
        return ret_off

    def call_far(self, sel, off, pushes, pop=0, d32_stack=False, timeout_s=60, regs=None):
        """Far-call sel:off with `pushes` = [(value, size_in_bytes), ...] in push order.

        Returns (eax, edx). Imports with a registered handler are served and the call resumes;
        an import without a handler raises ImportCalled."""
        uc = self.uc
        esp = self.ne.sp or 0x2000
        esp -= 0x20
        for val, size in pushes:
            esp -= size
            self.write(self.dgroup, esp, int(val).to_bytes(size, "little"))
        esp -= 4
        self.write(self.dgroup, esp, struct.pack("<HH", STUB_RET, STUB_SEL))
        uc.reg_write(x.UC_X86_REG_ESP, esp)
        uc.reg_write(x.UC_X86_REG_DS, self.dgroup)
        uc.reg_write(x.UC_X86_REG_ES, self.dgroup)
        uc.reg_write(x.UC_X86_REG_SS, self.dgroup)
        for name, v in (regs or {}).items():
            uc.reg_write(getattr(x, "UC_X86_REG_" + name.upper()), v)
        uc.reg_write(x.UC_X86_REG_CS, sel)
        start = off
        while True:
            self.stop_reason = None
            uc.emu_start(start, 0xFFFFFFFF, timeout=int(timeout_s * 1_000_000))
            if self.stop_reason == "import":
                start = self._handle_import()
                continue
            break
        if self.stop_reason != "return":
            raise RuntimeError("call_far stopped: %s at %04x:%08x" % (
                self.stop_reason, uc.reg_read(x.UC_X86_REG_CS), uc.reg_read(x.UC_X86_REG_EIP)))
        self.final_esp = uc.reg_read(x.UC_X86_REG_ESP)
        return uc.reg_read(x.UC_X86_REG_EAX), uc.reg_read(x.UC_X86_REG_EDX)


if __name__ == "__main__":
    m = Machine()
    print("loaded %d segments, %d import thunks, autodata seg %d, entry %04x:%04x" % (
        len(m.ne.segs), len(m.imports), m.ne.autodata, sel_of(m.ne.cs), m.ne.ip))
    print("modules:", m.ne.modules)
