"""ADV only. Pack each displayed line into two rows of the existing 512px glyph texture, and draw it proportionally.

A cell is 19x20 texels. Line n is packed at 80n (columns 0-19) and 80n + 40 (columns 20-37): the 20 blank rows between
two strips keep the top of one (☆, □, ~) from showing under the other. Every letter lies in rows 4 to 23 of its strip.

The game draws every cell 14 px wide on a grid. Here a letter starts where the advances of the ones before it end. Each
letter's advance is kept in its own cell record (12 bytes at message+1a60, 55 to a row; byte 10 is free), in 1/16 px."""
import struct

from fit import SIXTEENTHS

TOP = 4
STUBS = 0x387c, 0x3944      # a rotation matrix from three angles that nothing calls, points at or branches to


def branch(at, to, op=0x10000000):
    return op | (to - at - 4 >> 2 & 0xffff)


def patch(elf, data):
    def words(addr, *values):
        for i, val in enumerate(values):
            p = addr + 4*i
            if p in elf.ref_at:
                raise ValueError(f'relocation at {p:x}')
            struct.pack_into('<I', data, elf.off(p), val)

    # 14568 is only used by ebbcc (one NUL-terminated line per call, trailing LF).
    # Start at four times the old y. Advance to the next strip at 20*cellWidth.
    words(0x14600, 0x001ef080)  # sll fp,fp,2
    words(0x14628, 0x12c40009)  # beq s6,a0,14650. Keep relocated mutex load in delay slot.
    words(0x14630,
          0x8fa50058,  # lw a1,58(sp)
          0x00053080,  # sll a2,a1,2
          0x00c53021,  # addu a2,a2,a1
          0x00063080,  # sll a2,a2,2
          0x14d40008,  # bne a2,s4,14664
          0x8fa6003c,  # lw a2,3c(sp)
          0x10000004,  # b 1465c
          0x03c6f021)  # addu fp,fp,a2
    # Finish at LF after the original rectangle flush. No second line in this call.
    words(0x14658,
          0x10000092,  # b 148a4
          0x0000a025,  # move s4,zero (both paths)
          0x03c6f021)  # addu fp,fp,a2 (next strip only: two cells down)

    # 14b84 only draws this grid. Work in integer pixels. The first cell starts at u=0.
    # The original took the line's top from its highest letter (record at +7c), which lifts a line of "......" to the
    # top of its row. Take it from the row number instead. s1 = cell height, a2 = row.
    words(0x14bd4, 0x00063080)  # sll a2,a2,2
    words(0x14be8, 0x00d10018)  # mult a2,s1
    words(0x14bf0,
          0x00009812,          # mflo s3
          0x26730000 | TOP)    # addiu s3,s3,TOP
    words(0x14c00,
          0x00115840,  # sll t3,s1,1
          0x2a020014,  # slti v0,s0,20
          0x026b5821)  # addu t3,s3,t3
    words(0x14c24, 0x0162980a)  # movz s3,t3,v0
    words(0x14c50,
          0x2608ffec,  # addiu t0,s0,-20
          0x2a090014,  # slti t1,s0,20
          0x0109800a,  # movz s0,t0,t1
          0x02500018,  # mult s2,s0
          0x02608025,  # move s0,s3
          0x02119821,  # addu s3,s0,s1
          0x00008812,  # mflo s1
          0x02329021,  # addu s2,s1,s2
          0, 0)

    if any(a in elf.xrefs or a in elf.ref_at for a in range(*STUBS, 4)):
        raise ValueError(f"{STUBS[0]:x} is in use")
    # A letter is packed: s5 is past its UTF-16 unit in the text at message+98+192*row, sp+30 is its advance * 64.
    keep = STUBS[0]
    words(0x14860, branch(0x14860, keep))       # was b 1489c. Keep the load in the delay slot.
    words(keep,
          0x8fa8005c,                           # lw t0,5c(sp) = the caller's s0, the message
          0x8d091a18,                           # lw t1,1a18(t0) = row
          0x00095180,                           # sll t2,t1,6
          0x000959c0,                           # sll t3,t1,7
          0x014b5021,                           # addu t2,t2,t3
          0x01485021,                           # addu t2,t2,t0
          0x02aa5023,                           # subu t2,s5,t2 = 9a + 2 * column
          0x000a5840,                           # sll t3,t2,1
          0x014b5021,                           # addu t2,t2,t3
          0x000a5040,                           # sll t2,t2,1 = 39c + 12 * column
          0x240b0294,                           # addiu t3,zero,294
          0x012b0018,                           # mult t1,t3
          0x00005812,                           # mflo t3
          0x014b5021,                           # addu t2,t2,t3
          0x01485021,                           # addu t2,t2,t0
          0x8fa40030,                           # lw a0,30(sp)
          0x240b0000 | SIXTEENTHS,              # addiu t3,zero,SIXTEENTHS
          0x008b0018,                           # mult a0,t3
          0x00002012,                           # mflo a0
          0x00042202,                           # srl a0,a0,8
          branch(keep + 4 * 20, 0x1489c),
          0xa1440000 | 0x1a60 + 10 - 0x39c)     # sb a0,16ce(t2)
    # The draw loop's call of 14b84 for the cell s1 of the row at s2+1a60: a3 = x.
    draw = keep + 4 * 22
    words(draw,
          0x264c1a60,                           # addiu t4,s2,1a60
          0x85870000,                           # lh a3,0(t4) = x of the row
          0x00006825,                           # move t5,zero
          0x11910004,                           # beq t4,s1,+4
          0x918e000a,                           # lbu t6,a(t4)
          0x258c000c,                           # addiu t4,t4,c
          0x1000fffc,                           # b -4
          0x01ae6821,                           # addu t5,t5,t6
          0x000d6902,                           # srl t5,t5,4
          branch(draw + 4 * 9, 0x14b84),
          0x00ed3821)                           # addu a3,a3,t5
    if elf.u32(0xeb8e0) != 0x0c000000 | 0x14b84 >> 2:
        raise ValueError("eb8e0 is not the known call")
    struct.pack_into('<I', data, elf.off(0xeb8e0), 0x0c000000 | draw >> 2)   # the call's relocation stays right
