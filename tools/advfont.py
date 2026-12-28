"""ADV only. Pack each displayed line into two rows of the existing 512px glyph texture."""
import struct


def patch(elf, data):
    def words(addr, *values):
        for i, val in enumerate(values):
            p = addr + 4*i
            if p in elf.ref_at:
                raise ValueError(f'relocation at {p:x}')
            struct.pack_into('<I', data, elf.off(p), val)

    # 38 columns, advance 10px. The vertical advance and the 55-slot arrays stay intact.
    words(0xebc78, 0x3408000a)  # ori t0,zero,10
    words(0xeb8cc, 0x3409000a)  # ori t1,zero,10

    # 14568 is only used by ebbcc (one NUL-terminated line per call, trailing LF).
    # Start at twice the old y. Advance to the next texture row at 20*cellWidth.
    words(0x14600, 0x001ef040)  # sll fp,fp,1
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
    words(0x14658, 0x10000092, 0x0000a025, 0)  # b 148a4 / move s4,zero / nop

    # 14b84 only draws this grid. Work in integer pixels. The first cell starts at u=0.
    words(0x14c00,
          0x8673007c,  # lh s3,7c(s3) = top of the line
          0x2a020014,  # slti v0,s0,20
          0x02715821)  # addu t3,s3,s1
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
