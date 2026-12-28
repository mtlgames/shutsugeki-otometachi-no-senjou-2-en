# Script files (`USRDIR/DATA/SCRIPT/**/*.SD`, 255 files)

## Container - verified (`tools/sd.py`, `tests/test_recon.py` over all 255; loader at EBOOT 0x1d6bc)

| At | What |
|---|---|
| 0x000 | `MoesenDX Script 1.00`; u32 at 0x100 (15913 in MAIN.SD, meaning unknown) |
| 0x184 | u32 n, n * (name[64], u32 offset): labels |
| next | u32 n, n * 68 bytes: variables |
| next | u32 n, n * 268 bytes: third table (empty in every file) |
| next | u32 (0 in every file), then the bytecode (the "code base") |

Label offsets are relative to the code base (two labels in CHAPTER1_00_SLG.SD point at the very end). The loader reads the whole file into a buffer sized from the file (0xe240),
so a file may grow.

`tests/test_identity.py` verifies that `sd.rebuild` writes the 3,727 labels across all scripts byte-exactly
(cp932 names padded with zeros, little-endian offsets). It preserves the variable and third tables verbatim.
Pass updated label offsets with edited code. The caller must also update jumps within the code.

## Encoding - verified (decoded strings)

Plain cp932, NUL-terminated, inline in the bytecode. `\n` is a line break. No font table.

## Bytecode - partly read, phase 4 needs it in full

- verified (disassembly): step function 0x1e4a0 (pc = obj+0x11c) reads one opcode byte, `%` (0x25) ends; vtable
  (0x2aef7c) +0x78 -> 0x71ed0 (opcodes 0x44-0x51), else 0x72198, else 0x1e7c4 (jump table 0x27ff90, 71 entries).
- verified (disassembly): a "value" operand is 1 type byte + u32 (0x1ffabc): 0 = immediate, 1 = variable.
  String helpers and label jumps: 0x1ff988 (jump to label index).
- guess (bytes seen): opcode 0x19 + u32 is a jump to a code-relative offset. If so, editing text moves targets: the
  extractor must know every opcode's operands to relocate jumps and label offsets. Read the three handler tables for
  operand formats, then prove with `encode(decode()) == file` and a moved-jump boot test.

## Script VM at run time - verified (used by `tools/debug/warp.py`)

Module base 0x08804000. `step(obj)` 0x1e4a0: obj+0x114 file buffer, +0x118 code base, +0x11c pc (absolute),
+0x13c script name. `load(obj, name)` 0x1d6bc reads `DATA/SCRIPT/<name>.SD` and leaves the pc alone; it yields
while reading, so steps of the same VM run in between. All ADV chapters are in MAIN/MAIN (`N_XX_ADV_Start` labels);
the intermission swaps the VM between `main\main` and `INTER\<chapter>_<who>`. An INTER script loaded cold and run
from `start` returns to the title, so reach the intermission through the chapter flow.

Message opcode `0x15`: u32 id, `00 ffffffff 00 ffffffff 00`, speaker cstr, second cstr (empty), u32 line count,
line cstrs (each ends `\n`). `%` (0x25) ends a script.

## Text inventory (unique cp932 strings holding kana, NUL-split)

| Where | Unique strings | Chars |
|---|---|---|
| SCRIPT/MAIN | 18,135 | 307,280 |
| SCRIPT/INTER | 13,904 | 238,729 |
| SCRIPT/SLG | 3,143 | 50,999 |
| SCRIPT/TUTORIAL, CUTIN | 343 | 6,087 |
| all scripts, deduplicated | 34,651 | 593,780 |

The SLG and INTER files repeat a large common block, so translate by string, not by file.
