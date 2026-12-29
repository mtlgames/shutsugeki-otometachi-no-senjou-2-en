"""Read-only helpers for the decrypted PSP EBOOT (work/elf/EBOOT.ELF).

  python -X utf8 tools/elfx.py str REGEX          strings (cp932/ASCII) matching, with their xrefs
  python -X utf8 tools/elfx.py xref ADDR          code/data sites that reference a vaddr
  python -X utf8 tools/elfx.py dis ADDR [N]       N instructions (default 80), string refs annotated
  python -X utf8 tools/elfx.py fn ADDR            disassemble the function containing ADDR
Addresses are vaddrs (file offset = vaddr + 0xC0 in the code segment). Relocations give the xrefs.
"""
import collections
import re
import struct
import sys
from pathlib import Path

ELF = Path(__file__).resolve().parents[1] / "work" / "elf" / "EBOOT.ELF"


class Elf:
    def __init__(self, path=ELF):
        d = self.d = Path(path).read_bytes()
        phoff, shoff = struct.unpack_from("<II", d, 28)
        phn, = struct.unpack_from("<H", d, 44)
        shn, = struct.unpack_from("<H", d, 48)
        self.segs = [struct.unpack_from("<8I", d, phoff + 32 * i) for i in range(phn)]
        self.xrefs = collections.defaultdict(list)
        self.ref_at = {}
        for i in range(shn):
            _, typ, _, _, off, size = struct.unpack_from("<6I", d, shoff + 40 * i)
            if typ == 0x700000A0:
                self._relocs(off, size)

    def _relocs(self, off, size):
        his, last = {}, None   # by the register the lui loads: a lo can follow another symbol's hi
        for i in range(off, off + size, 8):
            r_off, info = struct.unpack_from("<II", self.d, i)
            kind, ofs, adr = info & 0xFF, info >> 8 & 0xFF, info >> 16 & 0xFF
            at = r_off + self.segs[ofs][2]
            word = self.u32(at)
            base = self.segs[adr][2]
            if kind == 2:
                self._add(base + word, at)
            elif kind == 4:
                self._add((word & 0x3FFFFFF) * 4 + base, at)
            elif kind == 5:
                last = his[word >> 16 & 31] = (at, word & 0xFFFF)
            elif kind == 6 and last:
                lo = (word & 0xFFFF ^ 0x8000) - 0x8000
                hi_at, hi = his.get(word >> 21 & 31, last)
                target = ((hi << 16) + lo + base) & 0xFFFFFFFF
                self._add(target, at)
                self.ref_at.setdefault(hi_at, target)

    def _add(self, target, at):
        self.xrefs[target].append(at)
        self.ref_at[at] = target

    def off(self, vaddr):
        for p in self.segs[:2]:
            if p[2] <= vaddr < p[2] + p[4]:
                return p[1] + vaddr - p[2]
        return None

    def u32(self, vaddr):
        o = self.off(vaddr)
        return struct.unpack_from("<I", self.d, o)[0] if o is not None else 0

    def cstr(self, vaddr):
        o = self.off(vaddr)
        if o is None:
            return None
        raw = self.d[o:self.d.find(b"\0", o)]
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            return None
        return s if s and all(c.isprintable() or c in "\r\n\t" for c in s) else None

    def strings(self, lo=0, hi=None):
        seg = self.segs[0]
        data = self.d[seg[1]:seg[1] + seg[4]]
        for m in re.finditer(rb"[^\0]+", data):
            s = self.cstr(m.start())
            if s:
                yield m.start(), s

    def fn_start(self, vaddr):
        a = vaddr & ~3
        while a > 0 and not (self.u32(a) >> 16 == 0x27BD and self.u32(a) & 0x8000):
            a -= 4
        return a

    def dis(self, start, count=None):
        from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs
        md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
        a, n = start, 0
        while count is None or n < count:
            ins = next(md.disasm(self.d[self.off(a):self.off(a) + 4], a), None)
            text = f"{ins.mnemonic} {ins.op_str}" if ins else f".word {self.u32(a):#010x}"
            note = ""
            if a in self.ref_at:
                t = self.ref_at[a]
                s = self.cstr(t)
                note = f"   ; -> {t:#x}" + (f" {s!r}" if s and len(s) > 1 else "")
                if ins and ins.mnemonic == "jal":
                    text = f"jal {t:#x}"
            yield f"{a:06x}  {text}{note}"
            # without a count: stop after the delay slot of the function's `jr $ra` that precedes a new prologue
            if count is None and self.u32(a - 4) == 0x03E00008:
                nxt = self.u32(a + 4)
                if nxt >> 16 == 0x27BD and nxt & 0x8000 or n > 3000:
                    return
            a += 4
            n += 1


def main(argv):
    e = Elf()
    cmd = argv[0]
    if cmd == "str":
        pat = re.compile(argv[1])
        for a, s in e.strings():
            if pat.search(s):
                print(f"{a:06x} {s!r}  xrefs: {' '.join(f'{x:x}' for x in e.xrefs.get(a, [])[:8])}")
    elif cmd == "xref":
        print(" ".join(f"{x:x}" for x in e.xrefs.get(int(argv[1], 16), [])))
    elif cmd == "dis":
        print("\n".join(e.dis(int(argv[1], 16), int(argv[2]) if len(argv) > 2 else 80)))
    elif cmd == "fn":
        print("\n".join(e.dis(e.fn_start(int(argv[1], 16)))))


if __name__ == "__main__":
    main(sys.argv[1:])
