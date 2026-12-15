#!/usr/bin/env python3
"""Stand-ins for the Win16 / DOS services that routines of DARK0001.EXE call, for use with ne_unicorn.

Each handler is registered under the import's name with a signature (return type, argument types):
u = 16-bit, i = signed 16-bit, l = 32-bit, p = far pointer (selector, offset). Arguments arrive in
declaration order. Only what a test needs is modelled; anything else raises ImportCalled.

Files are read from the original game folder, read-only (case-insensitive names).
"""
import os
import struct

from unicorn import x86_const as x
from unicorn import UC_HOOK_INTR

GAME = "/Users/gabriel/Desktop/ags/DARKSEED2/"
HFILE_ERROR = 0xFFFF


def cstring(m, ptr):
    sel, off = ptr
    out = bytearray()
    while len(out) < 260:
        b = m.read(sel, off + len(out), 1)[0]
        if b == 0:
            break
        out.append(b)
    return out.decode("latin1")


def find_in_game(name):
    name = name.replace("\\", "/").split("/")[-1]
    for f in os.listdir(GAME):
        if f.lower() == name.lower():
            return GAME + f
    return None


class Dos:
    """Registers-based DOS services (int 21h and the DOS3CALL import)."""

    def __init__(self, m):
        self.m = m
        self.dta = (m.dgroup, 0x80)
        self.log = []

    def reg(self, r):
        return self.m.uc.reg_read(getattr(x, "UC_X86_REG_" + r))

    def setreg(self, r, v):
        self.m.uc.reg_write(getattr(x, "UC_X86_REG_" + r), v)

    def carry(self, on):
        fl = self.m.uc.reg_read(x.UC_X86_REG_EFLAGS)
        self.m.uc.reg_write(x.UC_X86_REG_EFLAGS, (fl | 1) if on else (fl & ~1))

    def int21(self):
        ah = (self.reg("EAX") >> 8) & 0xFF
        self.log.append(ah)
        if ah == 0x1A:      # set DTA to DS:DX
            self.dta = (self.reg("DS"), self.reg("EDX") & 0xFFFF)
        elif ah == 0x2F:    # get DTA into ES:BX
            self.setreg("ES", self.dta[0])
            self.setreg("EBX", self.dta[1])
        elif ah == 0x4E:    # find first: DS:DX = file name; the DTA contents are not modelled
            name = cstring(self.m, (self.reg("DS"), self.reg("EDX") & 0xFFFF))
            if find_in_game(name):
                self.setreg("EAX", 0)
                self.carry(False)
            else:
                self.setreg("EAX", 2)
                self.carry(True)
        else:
            raise NotImplementedError("int 21h AH=%02x" % ah)


def install(m):
    dos = Dos(m)
    m.dos = dos
    m.files = {}
    m._next_handle = 5

    def intr(uc, intno, user):
        if intno == 0x21:
            dos.int21()
        else:
            raise NotImplementedError("int %02xh" % intno)
    uc_hook = m.uc.hook_add(UC_HOOK_INTR, intr)

    h = m.import_handlers

    def global_alloc(m, flags, size):
        return m.global_alloc(size)

    def global_lock(m, handle):
        return (handle, 0)

    def lopen(m, ptr, mode):
        path = find_in_game(cstring(m, ptr))
        if not path:
            return HFILE_ERROR
        fh = open(path, "rb")
        hd = m._next_handle
        m._next_handle += 1
        m.files[hd] = fh
        return hd

    def lclose(m, hd):
        m.files.pop(hd).close()
        return 0

    def hread(m, hd, ptr, n):
        data = m.files[hd].read(n)
        sel, off = ptr
        # huge pointers: a block over 64 KB spans consecutive selectors 8 apart
        pos = 0
        while pos < len(data):
            o = (off + pos) & 0xFFFF
            s = sel + 8 * ((off + pos) >> 16)
            take = min(len(data) - pos, 0x10000 - o)
            m.write(s, o, data[pos:pos + take])
            pos += take
        return len(data)

    def lread(m, hd, ptr, n):
        return hread(m, hd, ptr, n)

    def llseek(m, hd, offset, origin):
        if offset >= 0x80000000:
            offset -= 0x100000000
        return m.files[hd].seek(offset, origin)

    h["GLOBALALLOC"] = (global_alloc, ("u", "ul"))
    h["GLOBALFREE"] = (lambda m, hd: (m.global_free(hd), 0)[1], ("u", "u"))
    h["GLOBALLOCK"] = (global_lock, ("p", "u"))
    h["GLOBALUNLOCK"] = (lambda m, hd: 0, ("u", "u"))
    h["_LOPEN"] = (lopen, ("u", "pi"))
    h["_LCLOSE"] = (lclose, ("u", "u"))
    h["_LREAD"] = (lread, ("u", "upu"))
    h["_HREAD"] = (hread, ("l", "upl"))
    h["_LLSEEK"] = (llseek, ("l", "uli"))

    def raw_cstring(m, ptr):
        return cstring(m, ptr).encode("latin1") + b"\0"

    def lstrcpy(m, dst, src):
        data = raw_cstring(m, src)
        m.write(dst[0], dst[1], data)
        return dst

    def lstrcat(m, dst, src):
        cur = len(raw_cstring(m, dst)) - 1
        m.write(dst[0], dst[1] + cur, raw_cstring(m, src))
        return dst

    def lstrcpyn(m, dst, src, n):
        data = raw_cstring(m, src)[:max(n - 1, 0)] + b"\0"
        if n > 0:
            m.write(dst[0], dst[1], data)
        return dst

    def lstrcmp(m, a, b):
        x1, x2 = raw_cstring(m, a), raw_cstring(m, b)
        return (x1 > x2) - (x1 < x2)

    def lstrcmpi(m, a, b):
        x1, x2 = raw_cstring(m, a).lower(), raw_cstring(m, b).lower()
        return (x1 > x2) - (x1 < x2)

    def hmemcpy(m, dst, src, n):
        m.write(dst[0], dst[1], m.read(src[0], src[1], n))

    h["LSTRCPY"] = (lstrcpy, ("p", "pp"))
    h["LSTRCAT"] = (lstrcat, ("p", "pp"))
    h["LSTRCPYN"] = (lstrcpyn, ("p", "ppi"))
    h["LSTRLEN"] = (lambda m, p: len(raw_cstring(m, p)) - 1, ("i", "p"))
    h["LSTRCMP"] = (lstrcmp, ("i", "pp"))
    h["LSTRCMPI"] = (lstrcmpi, ("i", "pp"))
    h["HMEMCPY"] = (hmemcpy, ("v", "ppl"))
    h["LOCKSEGMENT"] = (lambda m, s: s, ("u", "u"))
    h["UNLOCKSEGMENT"] = (lambda m, s: 0, ("u", "u"))

    def dos3call(m):
        dos.int21()
        return None
    h["DOS3CALL"] = (dos3call, ("v", ""))
    return dos
