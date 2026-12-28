"""Glyph advances of a PSP system font (.pgf), laid out as in PPSSPP's Core/Font/PGF.cpp.

  python -X utf8 tools/pgf.py            writes tools/font_widths.json (ASCII advances in font pixels) from PPSSPP's jpn0
"""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "tools/ppsspp/assets/flash0/font/jpn0.pgf"
WIDTHS = ROOT / "tools/font_widths.json"


def advances(d, chars):
    def bits(base, pos, n):
        p = base + pos // 8
        return int.from_bytes(d[p:p + 9], "little") >> pos % 8 & (1 << n) - 1

    size, = struct.unpack_from("<H", d, 2)
    if d[4:8] != b"PGF0":
        raise ValueError("not a PGF font")
    revision, _, map_len, ptr_len, map_bpe, ptr_bpe = struct.unpack_from("<6i", d, 8)
    first, last = struct.unpack_from("<2H", d, 182)
    dims, xadj, yadj, adv = d[258:262]
    shadow_len, shadow_bpe = struct.unpack_from("<2i", d, 364)
    p = size
    p += 8 * (dims + xadj + yadj)
    advance = [struct.unpack_from("<i", d, p + 8 * i)[0] for i in range(adv)]
    p += 8 * adv + (shadow_len * shadow_bpe + 31) // 32 * 4
    if revision == 3:
        n1, n2 = struct.unpack_from("<i", d, 396)[0], struct.unpack_from("<i", d, 404)[0]
        p += 4 * (n1 + n2)
    table = p
    pointers = table + (map_len * map_bpe + 31) // 32 * 4
    glyphs = pointers + (ptr_len * ptr_bpe + 31) // 32 * 4
    out = {}
    for c in chars:
        if not first <= ord(c) <= last:
            raise ValueError(f"no glyph for {c!r}")
        index = bits(table, (ord(c) - first) * map_bpe, map_bpe)
        at = bits(pointers, index * ptr_bpe, ptr_bpe) * 32
        flags = bits(glyphs, at + 42, 6)
        at += 48 + 7 + 9                        # shadow flags, shadow id
        for flag, wide in ((4, 64), (8, 64), (16, 64)):
            at += 8 if flags & flag else wide
        out[c] = (advance[bits(glyphs, at, 8)] if flags & 32 else bits(glyphs, at, 32)) / 64
    return out


if __name__ == "__main__":
    got = advances(FONT.read_bytes(), [chr(i) for i in range(32, 127)])
    WIDTHS.write_text(json.dumps(got, indent=0) + "\n", encoding="utf-8", newline="\n")
    print(got)
