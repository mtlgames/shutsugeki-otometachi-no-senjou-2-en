"""Unit and weapon names wider than their column are drawn narrower, so that they need no abbreviations (docs/decisions.md D4).

13e60(texture, colour, align, x, y, scale) draws a run of text. align uses bits 0-3 only. The stub below reads a width in
pixels from bits 4 up, and gives 15194, which takes both scales, a smaller horizontal one when the run is wider than
that. It stands in 184e0, an intersection test that nothing calls, points at or branches to.
"""
import struct

import advfont

DRAW, QUAD, STUB, ROOM = 0x13e60, 0x15194, 0x184e0, 0x40
# Loops of QUAD calls that go through two words each after status_line's stub, which set the most pixels and branch to
# STUB: (address, most pixels, calls)
QUADS = ((0x39f0, 112, (0x921e4, 0x923a8, 0x926e4)),   # settings labels, x=43 (focus arrow) to the button at x=160
         (0x39f8, 108, (0xdc958, 0xdca80)))            # campaign briefing's armies, x=102 to the first digits at 213
HELPERS = (0x39b4, 0x3a20), (STUB, STUB + ROOM)        # unused functions that the stubs stand in
# the unit sheet (efc28): copied to the stack from 28984a, {x, y, align, colour}, and 289932, {x, align, colour}
SHEET = {0x28984a + 8 * 1 + 4: 90,   # branch, from x=384
         0x28984a + 8 * 2 + 4: 96,   # unit type, x=84 to the Crew Type label (gfx/ui.tsv) at 185
         0x28984a + 8 * 3 + 4: 68,   # crew type, x=242 to the Move Type label at 313
         0x289932 + 2: 94}           # weapon name, x=9 to the power column's digits at 106
CREW_X = 0x28984a + 8 * 3
# the type column of the two unit lists, x=14 to the rule at 104: address, instruction there (move a2,zero; mov.s f15,f22)
LIST = {0xf3858: (0x00003025, 88), 0xf6df4: (0x4600b3c6, 88)}
# the income report's four labels, centred in the orange band: address of x (centre) and its register bits, of align=1, of
# the call. The stub draws from the left, so they start half their most pixels before the centre.
REPORT = 48, ((0xa1aec, 0x26450000, 0xa1af4, 0xa1b04), (0xa1b34, 0x26440000, 0xa1b7c, 0xa1b78),
              (0xa1b9c, 0x26440000, 0xa1bd8, 0xa1bd4), (0xa1bfc, 0x26450000, 0xa1c0c, 0xa1c1c))


def branch(op, at, to):
    return op | (to - at - 4 >> 2 & 0xffff)


def status_line(elf, data, word):
    """The line under every screen (button prompts, battle footer), set by a2224 and drawn centred by a2104.

    Its cp932 -> UTF-16 stack buffer held 63 characters: longer English was cut. The frame grows to hold 127, the size
    of the window's own cached copy. The draw call goes through a stub that narrows a line wider than the screen; the
    stub stands in 39b4, a vector math helper that nothing calls, points at or branches to, and leaves by a PC-relative
    branch, which needs no relocation."""
    for at, old, new in ((0xa2224, 0x27bdff70, 0x27bdfef0), (0xa2228, 0xafb10084, 0xafb10104),
                         (0xa2230, 0xafb20088, 0xafb20108), (0xa2238, 0xafb00080, 0xafb00100),
                         (0xa2244, 0xafbf008c, 0xafbf010c), (0xa2270, 0x34050080, 0x34050100),
                         (0xa22b4, 0x8fb00080, 0x8fb00100), (0xa22b8, 0x8fb10084, 0x8fb10104),
                         (0xa22bc, 0x8fb20088, 0x8fb20108), (0xa22c0, 0x8fbf008c, 0x8fbf010c),
                         (0xa22c8, 0x27bd0090, 0x27bd0110)):
        word(at, old, new)
    stub, draw = 0x39b4, 0x13f50
    code = [
        0x84890004,                              # lh t1,4(a0)
        0x848a0010,                              # lh t2,10(a0)
        0x012a4821,                              # addu t1,t1,t2 = the run's width
        0x44898000,                              # mtc1 t1,f16
        0x46808420,                              # cvt.s.w f16,f16
        0x3c0843eb,                              # lui t0,470.0
        0x44888800,                              # mtc1 t0,f17
        0x46108c43,                              # div.s f17,f17,f16 = the widest scale that fits
        0x460e883c,                              # c.lt.s f17,f14
        0,                                       # the PSP needs a gap here; the game's own code always has one
        0x45000002,                              # bc1f: it fits
        0,
        0x46008b86,                              # mov.s f14,f17 = horizontal scale
        branch(0x10000000, stub + 4 * 13, draw),  # b 13f50
        0,
    ]
    if any(a in elf.xrefs or a in elf.ref_at for a in range(stub, stub + 4 * len(code), 4)):
        raise ValueError("39b4 is in use")
    struct.pack_into(f"<{len(code)}I", data, elf.off(stub), *code)
    word(0xa21d8, 0x0c000000 | draw >> 2, 0x0c000000 | stub >> 2)   # the call's relocation stays right


def patch(elf, data):
    def word(at, old, new):
        if elf.u32(at) != old:
            raise ValueError(f"{at:x} holds {elf.u32(at):08x}, not {old:08x}")
        struct.pack_into("<I", data, elf.off(at), new)

    def half(at, old, new):
        if struct.unpack_from("<h", elf.d, elf.off(at))[0] != old:
            raise ValueError(f"the sheet's table at {at:x} is not the known one")
        struct.pack_into("<h", data, elf.off(at), new)

    if any(a in elf.xrefs or a in elf.ref_at for a in range(STUB, STUB + ROOM, 4)):
        raise ValueError("184e0 is in use")
    code = [
        0x00064102,                                 # srl t0,a2,4 = the most pixels
        branch(0x11000000, STUB + 4, DRAW),         # beqz t0: the plain way
        0x84890004,                                 # lh t1,4(a0)
        0x848a0010,                                 # lh t2,10(a0)
        0x012a4821,                                 # addu t1,t1,t2 = the run's width
        0x44897800,                                 # mtc1 t1,f15
        0x44888000,                                 # mtc1 t0,f16
        0x46807be0,                                 # cvt.s.w f15,f15
        0x46808420,                                 # cvt.s.w f16,f16
        0x460f8403,                                 # div.s f16,f16,f15
        0x460e803c,                                 # c.lt.s f16,f14
        0x460073c6,                                 # mov.s f15,f14 = vertical scale
        branch(0x45000000, STUB + 4 * 12, QUAD),    # bc1f: it fits
        0,
        branch(0x10000000, STUB + 4 * 14, QUAD),    # b
        0x46008386,                                 # mov.s f14,f16 = horizontal scale
    ]
    struct.pack_into(f"<{len(code)}I", data, elf.off(STUB), *code)

    jal, to_stub = 0x0c000000 | DRAW >> 2, 0x0c000000 | STUB >> 2   # the relocation of each call stays right
    for call in (0xeffac, 0xf0060, 0xf385c):
        word(call, jal, to_stub)
    for at, most in SHEET.items():
        half(at, 0, most << 4)
    half(CREW_X, 220, 242)
    word(0xf6e14, 0x0c000000 | QUAD >> 2, to_stub)
    # -> ori a2,zero,most << 4. The database list's f15 (vertical scale) is the f14 that the stub copies there.
    for at, (old, most) in LIST.items():
        word(at, old, 0x34060000 | most << 4)
    most, labels = REPORT
    for x, add, align, call in labels:
        word(x, add | 37, add | 37 - most // 2)
        word(align, 0x34060001, 0x34060000 | most << 4)
        word(call, jal, to_stub)
    status_line(elf, data, word)
    for at, most, calls in QUADS:
        if any(a in elf.xrefs or a in elf.ref_at for a in (at, at + 4)):
            raise ValueError(f"{at:x} is in use")
        # beq zero,zero,STUB; ori a2,zero,most << 4
        struct.pack_into("<2I", data, elf.off(at), branch(0x10000000, at, STUB), 0x34060000 | most << 4)
        for call in calls:
            word(call, 0x0c000000 | QUAD >> 2, 0x0c000000 | at >> 2)
    # Two things that work in PPSSPP and not on a PSP: a branch in the delay slot of another, and a branch right after
    # the float comparison it depends on.
    def branches(w):
        return w >> 26 in (1, 2, 3, 4, 5, 6, 7) or w >> 21 == 0x228

    for lo, hi in (*HELPERS, advfont.STUBS):
        for at in range(lo, hi - 4, 4):
            if elf.u32(at) == struct.unpack_from("<I", data, elf.off(at))[0]:
                break                            # the end of the stubs
            a, b = struct.unpack_from("<2I", data, elf.off(at))
            if branches(b) and (branches(a) or a >> 21 == 0x230 and a & 0x30 == 0x30):
                raise ValueError(f"{at:x}: a branch too close to what precedes it")
    # the terrain matrix narrows row captions over 108 (at 2/3 scale) by itself; 115 still ends before the rule at x=86
    word(0x8bf94, 0x28a5006d, 0x28a50074)       # slti a1,a1,116
    word(0x8bf54, 0x3c0442d8, 0x3c0442e6)       # lui a0,115.0
