"""Put English into the disc's text banks: script containers, table files, and the program's own strings.

Used by the build and the marker build. A program string longer than its slot moves into the slots that others left. Most
code reaches a string through a lui/addiu pair whose high half several strings share, so such a string stays inside
its 64 KB window and only the low half changes. Strings reached through 32-bit pointers can go anywhere in the pool.
"""
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import advfont
import extract
import fields
import sd
import squeeze

SCRIPT = ("dialogue", "speaker", "choice", "chapter", "place")
ADDIU = 0x09


def window(pos):
    return pos + 0x8000 >> 16


def merged(elf, free):
    """Join free (address, size) runs that touch, or have only the padding to the next multiple of 4 between them."""
    out = []
    for at, size in sorted(free):
        if out and out[-1][0] + out[-1][1] <= at <= sum(out[-1]) + 3 & ~3 and not any(
                elf.d[elf.off(a)] for a in range(sum(out[-1]), at)):
            out[-1] = (out[-1][0], at + size - out[-1][0])
        elif size:
            out.append((at, size))
    return out


def place(elf, data, edits):
    """Write {vaddr: bytes} into data, moving what doesn't fit its slot."""
    free, moving = [], []
    for pos, new in edits.items():
        p = elf.off(pos)
        slot = data.index(0, p) - p + 1
        if len(new) < slot:
            data[p:p + len(new) + 1] = new + b"\0"
            free.append((pos + len(new) + 1, slot - len(new) - 1))
            continue
        sites = set(elf.xrefs.get(pos, ()))
        pointers = {a for a in sites if elf.u32(a) == pos}
        if not sites or any(elf.u32(a) >> 26 != ADDIU for a in sites - pointers):
            raise ValueError(f"string at {pos:x} is too long for its slot and can't move: {new!r}")
        if any(a in elf.xrefs for a in range(pos + 1, pos + slot)):
            raise ValueError(f"string at {pos:x} is also used from its middle")
        moving.append((pos, new, pointers, sites - pointers))
        free.append((pos, slot))
    free = merged(elf, free)
    # the ones tied to a window first, then the long ones: they are the hardest to place
    for pos, new, pointers, lows in sorted(moving, key=lambda m: (not m[3], -len(m[1]), m[0])):
        need = len(new) + 1
        fits = [(size, at) for at, size in free
                if -at % 4 + need <= size and (not lows or window(at + -at % 4) == window(pos))]
        if not fits:
            raise ValueError(f"no room left for the string at {pos:x}: {new!r}")
        size, at = min(fits)
        free.remove((at, size))
        to = at + -at % 4
        if size > to - at + need:
            free.append((to + need, size - (to - at) - need))
        p = elf.off(to)
        data[p:p + need] = new + b"\0"
        for a in pointers:
            struct.pack_into("<I", data, elf.off(a), to)
        for a in lows:
            struct.pack_into("<H", data, elf.off(a), to & 0xFFFF)


def edited_elf(raw, edits):
    elf, _ = fields.executable(raw)
    data = bytearray(elf.d)
    advfont.patch(elf, data)
    squeeze.patch(elf, data)
    # The database accessor shares the parser's type names. Redirect its LO16
    # to the detail view's display-only array. The first 57 types match.
    if elf.ref_at[0x10e4f0] != 0x29e7c8 or any(
            elf.u32(0x29e7c8 + i) == 0 or elf.cstr(elf.u32(0x29e7c8 + i)) != elf.cstr(elf.u32(0x29d318 + i))
            for i in range(0, 57 * 4, 4)):
        raise ValueError("unit type arrays differ")
    struct.pack_into("<H", data, elf.off(0x10e4f0), 0xd318)
    # The weapon list builds these one-kanji cells in code (ori $a0, $zero, imm): attack, both, defence, direct fire.
    for at, jp, en in ((0xf1934, "攻", b"A\0"), (0xf1938, "全", b"AD"), (0xf1968, "防", b"D\0"), (0xf19e8, "直", b"D\0")):
        if elf.u32(at) != 0x34040000 | int.from_bytes(jp.encode("cp932"), "little"):
            raise ValueError(f"unexpected code at {at:x}")
        data[elf.off(at):elf.off(at) + 2] = en
    place(elf, data, edits)
    return data


def program(raw, edits):
    import pyeboot
    data = edited_elf(raw, edits)
    with TemporaryDirectory() as tmp:
        src, signed, check = [Path(tmp) / filename for filename in ("input.elf", "output.bin", "check.elf")]
        src.write_bytes(data)
        pyeboot.sign(str(src), str(signed), "1")
        out = signed.read_bytes()
        if not out.startswith(b"~PSP") or not pyeboot.decrypt(str(signed), str(check)):
            raise ValueError("signing failed")
        if check.read_bytes() != data:
            raise ValueError("signed program failed round trip")
        return out


def insert(bank, raw, rows):
    """The bank's new bytes. rows: [(script row, English)]; a message is its lines, or a list of boxes of lines."""
    edits, messages = {}, {}
    for row, en in rows:
        start = int(row["id"].rsplit(":", 1)[1], 16)
        if row["box"] == "dialogue":
            boxes = [en.splitlines(True)] if isinstance(en, str) else en
            messages[start] = [[s.encode("cp932") for s in lines] for lines in boxes]
        else:
            edits[start] = en.encode(row.get("codec", "cp932"))
    if bank == extract.EBOOT:
        return program(raw, edits)
    if rows[0][0]["box"] in SCRIPT:
        result = sd.rewrite(raw, sd.inspect(raw), edits, messages=messages)
        sd.inspect(result)
        return result
    data = bytearray(raw)
    for field in reversed(list(fields.data_fields(bank, raw))):
        edit = edits.pop(field.pos, None)
        if edit is None:
            continue
        if field.limit is None:
            data[field.pos:field.end] = edit
        else:
            if len(edit) > field.limit:
                raise ValueError(f"{bank}:{field.pos:x} too long")
            data[field.pos:field.pos + len(edit) + 1] = edit + b"\0"
            if bank == "PARAM.SFO":
                struct.pack_into("<I", data, field.refs[0], len(edit) + 1)
    if edits:
        raise ValueError(f"{bank}: unmatched edits")
    return bytes(data)
