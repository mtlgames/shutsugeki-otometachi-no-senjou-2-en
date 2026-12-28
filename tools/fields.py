"""Text fields outside the VM. Positions are file offsets, except for EBOOT (vaddrs)."""
import re
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

import elfx


class Field(NamedTuple):
    pos: int
    end: int                   # exclusive, before NUL / delimiter
    box: str
    limit: int | None = None   # bytes excluding terminator, None for relocatable strings
    data: bool = False
    codec: str = "cp932"
    refs: tuple = ()


def fixed(d, p, size, box, data=False):
    end = d.find(0, p, p + size)
    if p + size > len(d):
        raise ValueError(f"short {box} field at {p:x}")
    if end < 0:
        end = p + size
    if end != p or d[end:p+size].strip(b"\0"):
        yield Field(p, end, box, max(size - 1, end - p), data)


# Table base, record stride, (relative offset, storage width, group).
RECORDS = {
    "CHARA/CHARADAT.BIN": (520, 676, [(2, 32, "pilot"), (34, 16, "short_name"),
                                    *((305 + i * 64, 64, "battle_quote") for i in range(3))]),
    "DATA/SLG/ITEMPARTS.DAT": (0, 355, [(2, 32, "part"), (99, 128, "compatible"),
                                        (227, 128, "part_help")]),
    "DATA/SLG/SKILL.DAT": (0, 205, [(2, 32, "skill"), (77, 128, "skill_help")]),
    "DATA/SLG/PRODUCTTYPE.DAT": (4, 2534, [(0, 32, "production")]),
    "DATA/EDIT/PRODUCTTYPE.DAT": (4, 2534, [(0, 32, "production")]),
    "DATA/EDIT/MYTROOP.DAT": (4, 188, [(9, 19, "unit")]),
    "DATA/SYS/BGMLIST.DAT": (0, 320, [(0, 64, "track")]),
    "DATA/SYS/SCGAL.DAT": (0, 84, [(40, 44, "gallery_title")]),
    "DATA/SYS/BUTTON.DAT": (0, 80, [(16, 64, "button_id")]),
    "DATA/SYS/MAPINFO.DAT": (0, 848, [(0, 44, "map_title"),
                                     *((44 + i * 44, 44, "condition") for i in range(6)),
                                     *((308 + i * 52, 52, "briefing") for i in range(5))]),
}


def map_fields(d):
    if d[:16] != b"OTSENSCENARI0005":
        raise ValueError("unexpected map version")
    for i in range(1, 17):
        base, size, count = struct.unpack_from("<III", d, 8 + 12 * i)
        if base + count * size > len(d):
            raise ValueError(f"bad map section {i}")
        for p in range(base, base + size * count, size):
            if i == 1:
                yield from fixed(d, p + 66, 402, "objectives")
                yield from fixed(d, p + 468, 402, "objectives")
            elif i == 2:
                yield from fixed(d, p + 16, 512, "scenario")
                yield from fixed(d, p + 538, 42, "map_title")
            elif i == 3:
                yield from fixed(d, p, 32, "army")
            elif i == 6:
                yield from fixed(d, p, 32, "map_marker")
            elif 7 <= i <= 15:
                yield from fixed(d, p + 1, 32, "unit")
            elif i == 16:
                yield from fixed(d, p, 32, "production")


def snapshot(d):
    # ICNOIRTPS contains an old game's VM and army state, including variable names.
    for p, n in [(266, 64), (330, 64), (1100, 36), (59140, 64), (59208, 64), (59276, 64),
                 (142136, 36), (2315520, 32)]:
        yield from fixed(d, p, n, "snapshot", True)
    for i in range(99):
        yield from fixed(d, 2183360 + 90 * i, 32, "snapshot", True)
    for i in range(256):
        p = 2192357 + 481 * i
        yield from fixed(d, p, 32, "snapshot", True)
        yield from fixed(d, p + 32, 16, "snapshot", True)


# Other non-numeric table cells are headers, matching keys, flags or enum literals.
CSV = {
    "LAND.DAT": (2, {0: "terrain"}),
    "WEAPON.DAT": (2, {1: "unit", **dict.fromkeys(range(74, 91, 4), "weapon")}),
    "RFWEAPON.DAT": (1, {1: "unit", **dict.fromkeys(range(3, 76, 18), "weapon")}),
    "WARM.DAT": (2, {0: "weapon"}),
    "ANTHEM.LST": (0, {0: "track"}),
}


def cells(d, headers, names):
    p = 0
    for i, line in enumerate(d.splitlines(keepends=True)):
        row = line.rstrip(b"\r\n")
        for j, m in enumerate(re.finditer(rb"(?:^|,)([^,]*)", row)):
            raw = m[1]
            if not raw:
                continue
            kind = names.get(j) if i >= headers else None
            if not kind and raw.isascii():
                continue
            yield Field(p + m.start(1), p + m.end(1), kind or ("header" if i < headers else "token"),
                        data=not kind)
        p += len(line)


def data_fields(path, d):
    file = path.split("/")[-1]
    if path in RECORDS:
        start, size, fields = RECORDS[path]
        if (len(d) - start) % size:
            raise ValueError(f"partial record in {path}")
        for base in range(start, len(d), size):
            for p, n, box in fields:
                yield from fixed(d, base + p, n, box, box == "button_id")
    elif path.endswith(".OTM"):
        yield from map_fields(d)
    elif path == "DATA/SYS/ICNOIRTPS.DAT":
        yield from snapshot(d)
    elif file in CSV:
        yield from cells(d, *CSV[file])
    elif path.endswith(".RUL") or re.fullmatch(r"PRO(DEF|USR)\d+\.DAT", file):
        for m in re.finditer(rb"^([^=\r\n]+)=([^\r\n]*)", d, re.M):
            if m[1] == b"Name":
                yield Field(m.start(2), m.end(2), "preset")
            elif not m[1].isascii():
                yield Field(m.start(1), m.end(1), "key", data=True)
    elif path == "PARAM.SFO":
        keys, values, count = struct.unpack_from("<III", d, 8)
        for i in range(count):
            p = 20 + i * 16
            k, fmt, length, size, offset = struct.unpack_from("<HHIII", d, p)
            if d[keys + k:].split(b"\0", 1)[0] == b"TITLE":
                a = values + offset
                yield Field(a, a + length - 1, "disc_title", size - 1, codec="utf-8", refs=(p + 4,))


def executable(raw):
    """Always derive the ELF from this disc, never from a previous working copy."""
    import pyeboot
    with TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "EBOOT.BIN", Path(tmp) / "EBOOT.ELF"
        src.write_bytes(raw)
        if not pyeboot.decrypt(str(src), str(dst)):
            raise ValueError("EBOOT conversion failed")
        e = elfx.Elf(dst)
    seg = e.segs[0]
    return e, e.d[seg[1]:seg[1] + seg[4]]


def elf_fields(e, d):
    # Relocated references, plus unreferenced strings in the packed error table.
    extra = {0x28cb4c}
    extra.update(m.start() for m in re.compile(b"[^\0]+").finditer(d, 0x28eb5b, 0x28ee00))
    for p in sorted(set(e.xrefs) | extra):
        if p in e.ref_at or p == 0x288694:  # relocation words, or 162 in an integer table
            continue
        system = 0x23e7c4 <= p <= 0x23f654
        if not system and not (0x27fd00 <= p < 0x28ee00 or p == 0x29d7a0):
            continue
        end = d.index(0, p)
        raw = d[p:end]
        if raw.isascii():
            continue
        codec = "utf-8" if system else "cp932"
        try:
            v = raw.decode(codec)
        except UnicodeDecodeError:
            continue
        if not all(c.isprintable() or c in "\r\n\t　" for c in v):
            continue
        refs = tuple(e.xrefs.get(p, ()))
        # The CSV and key=value readers compare against these tables, e.g. 0x116538.
        # 28bdfc is the boolean true token for LAND, WARM and WEAPON.
        token = p == 0x28bdfc or any(0x29e740 <= a < 0x29ea84 for a in refs)
        data = "ゴシック" in v or p in extra or token
        box = "parser" if token else "system" if system else "interface"
        yield Field(p, end, box, data=data, codec=codec, refs=refs)
