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

## Bytecode - verified on the 255 files by `sd.inspect` and `tests/test_extract.py`

- verified (disassembly): step function 0x1e4a0 (pc = obj+0x11c) reads one opcode byte, `%` (0x25) ends; vtable
  (0x2aef7c) +0x78 -> 0x71ed0 (opcodes 0x44-0x51), else 0x72198, else 0x1e7c4 (jump table 0x27ff90, 71 entries).
- verified (disassembly): a "value" operand is 1 type byte + u32 (0x1ffabc): 0 = immediate, 1 = variable.
  String helpers and label jumps: 0x1ff988 (jump to label index).
- The first code byte is zero. Walk from +1 through EOF, including code after a 25 command. The 292 occurrences
  of 25 all have five bytes of payload (00 then a word, usually 0, once 1). Two files end without this command.
  `sd.WIDTH` and `sd.INLINE` give the fixed widths and prefixes/suffixes around NUL strings. Unknown opcodes fail.
- 06 (call, handler 0x1e9d0) and 19 (jump, 0x1f4d8) take **code-relative u32 offsets**. All 610,679 targets
  resolve to command boundaries or EOF. 08 reads a sequence of five-byte operands through type 2 (0x1daec).
  A true condition skips the following five-byte 19. 07 takes a label index. 11 has a u32 variable and a u32
  count, then that many u32 label indices. 1a has a byte count, that many u32 label indices, then one choice
  string per index. 6a has two C strings (script and label). 6b/6c hold the chapter heading and place.
- The 345 label names beginning with * duplicate the original heading. Their offsets point one byte past
  6b, exactly at the start of the string. Keep symbolic names intact when relocating. Other labels point to
  instructions, EOF, or zero (unresolved). `sd.rewrite` adjusts both labels and direct offsets. Input edits
  map old string offsets to bytes without NUL. The optional messages mapping rewrites a whole
  message by first line offset including its u32 count. Each replacement line ends with LF.
- Cold boot proof in `work/qa/relocate/first.png`: prepend 17 bytes to each of the 177 message lines before
  the MAIN opening, replace the first story line (5cda5) with "Jump target reached!" and LF, patch the ISO
  and start New Game. The start label moved from 379982 to 382991. PPSSPP reached that message (pc 5d97c)
  without a warp. The regression test checks every MAIN branch after an insertion and rejects a jump into text.

## Script VM at run time - verified (used by `tools/debug/warp.py`)

Module base 0x08804000. `step(obj)` 0x1e4a0: obj+0x114 file buffer, +0x118 code base, +0x11c pc (absolute),
+0x13c script name. `load(obj, name)` 0x1d6bc reads `DATA/SCRIPT/<name>.SD` and leaves the pc alone; it yields
while reading, so steps of the same VM run in between. All ADV chapters are in MAIN/MAIN (`N_XX_ADV_Start` labels);
the intermission swaps the VM between `main\main` and `INTER\<chapter>_<who>`. An INTER script loaded cold and run
from `start` returns to the title, so reach the intermission through the chapter flow.

Message opcodes 15/16: u32 id, two value operands, voice path (empty for unvoiced), speaker, second name
(always empty), u32 line count, then that many C strings. All 68,301 lines end in exactly one LF before NUL.
The viewer uses two immediate -1 operands and an empty voice path.

## Text inventory (unique cp932 strings holding kana, NUL-split)

| Where | Unique strings | Chars |
|---|---|---|
| SCRIPT/MAIN | 18,135 | 307,280 |
| SCRIPT/INTER | 13,904 | 238,729 |
| SCRIPT/SLG | 3,143 | 50,999 |
| SCRIPT/TUTORIAL, CUTIN | 343 | 6,087 |
| all scripts, deduplicated | 34,651 | 593,780 |

These phase 1 estimates are superseded by the phase 4 inventory in [extraction.md](extraction.md).
