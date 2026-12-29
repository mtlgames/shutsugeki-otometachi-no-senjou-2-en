"""Moving program strings that outgrow their slot, on a tiny made-up program."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import inject  # noqa: E402

BASE = 0x280000


class Program:
    """Strings at 0x280000 and one in the next window, a pointer word and two addiu instructions."""

    def __init__(self):
        self.d = bytearray(0x100)
        for at, s in ((0x00, b"ab"), (0x04, b"cdefgh"), (0x0C, b"a long one here"), (0x20, b"xy")):
            self.d[at:at + len(s)] = s
        struct.pack_into("<I", self.d, 0x80, BASE)              # pointer to "ab"
        struct.pack_into("<I", self.d, 0x84, 0x24A50004)        # addiu a1, a1, lo("cdefgh")
        struct.pack_into("<I", self.d, 0x88, 0x24A5000C)        # addiu a1, a1, lo("a long one here")
        self.xrefs = {BASE: [BASE + 0x80], BASE + 4: [BASE + 0x84], BASE + 0xC: [BASE + 0x88]}

    def off(self, a):
        return a - BASE

    def u32(self, a):
        return struct.unpack_from("<I", self.d, a - BASE)[0]


def test_place():
    e = Program()
    data = bytearray(e.d)
    inject.place(e, data, {BASE: b"abcdefgh", BASE + 4: b"cd", BASE + 0xC: b"a"})
    to, = struct.unpack_from("<I", data, 0x80)
    p = to - BASE
    assert to != BASE and to % 4 == 0 and data[p:p + 9] == b"abcdefgh\0"
    assert data[4:7] == b"cd\0" and data[0xC:0xE] == b"a\0"     # what fits stays, code untouched
    assert data[0x84:0x8C] == e.d[0x84:0x8C] and data[0x20:0x23] == b"xy\0"


def test_low_half():
    e = Program()
    data = bytearray(e.d)
    inject.place(e, data, {BASE + 4: b"eleven char", BASE + 0xC: b"a"})
    lo, hi = struct.unpack_from("<HH", data, 0x84)
    assert hi == 0x24A5 and lo == 0x10 and data[lo:lo + 12] == b"eleven char\0"


def test_no_room_or_reference():
    e = Program()
    with pytest.raises(ValueError, match="no room"):
        inject.place(e, bytearray(e.d), {BASE: b"x" * 40})
    with pytest.raises(ValueError, match="can't move"):
        inject.place(e, bytearray(e.d), {BASE + 0x20: b"xyz123"})
