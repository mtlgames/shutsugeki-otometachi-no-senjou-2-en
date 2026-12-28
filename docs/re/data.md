# Text outside the scripts, fonts, free space

## EBOOT - verified (`tools/elfx.py`)

- `PSP_GAME/SYSDIR/EBOOT.BIN` is `~PSP` encrypted; `pyeboot.decrypt(in, work/elf/EBOOT.ELF)` gives the ELF.
  Code segment vaddr 0 = file offset 0xC0. Relocations (type 0x700000A0) identify direct xrefs (`elfx.py xref`).
- The save and utility dialogs at 0x23e7c4 through 0x23f654 are **UTF-8**, including format strings.
  The 28 prompts round-trip separately. The 993 cp932 entries are in 0x27fd00..0x28ee00 plus 全兵器
  at 0x29d7a0. The first two pools are interleaved with non-string data. A NUL-split misses 0x281264 and
  0x286668, both of which have direct references. The byte A2 at 0x288694 is part of a table of integers.
- Pointers: 32-bit words and `lui`/`addiu` pairs. For code references the exported address is the low
  instruction. Resolve the high relocation too before repointing. Check for a shared high word. Never
  overwrite bytes after NUL based on alignment alone. Unreferenced library errors are recorded as data.
- Parser tables 0x29e740..0x29ea84 include terrain, altitude, movement and weapon categories, and keys
  for rule and production settings. Example: 0x1164c4 loads the terrain table, then 0x116538 compares
  a cell to each entry with strcmp (0x1c6794). Preserve matching literals. Check for reuse on screen in
  the marker build, particularly 0x28b628 and 0x28ba40 which also have direct code references.

## Data files - verified by extraction and byte comparison in tests/test_extract.py

| File(s) | Kind | Japanese |
|---|---|---|
| `DATA/SLG`, `DATA/EDIT` | 355-byte ITEMPARTS, 205-byte SKILL, 2534-byte PRODUCTTYPE, 188-byte MYTROOP | names, compatibility and descriptions |
| `DATA/SYS` | BGMLIST 320, SCGAL 84, MAPINFO 848 | tracks, gallery and 512 briefings with 7 title/condition fields and 5 lines each |
| `DATA/{SLG,EDIT}`, `RF/RFWEAPON.DAT` | cp932 CSV, original CRLF | LAND and WARM col 0, WEAPON cols 1 and 74..90 step 4, RF cols 1 and 3..75 step 18, ANTHEM col 0 (zero-based) |
| `DATA/RULE`, `RULE`, `DATA/SLG/PRO{DEF,USR}*` | key=value text | preset names in Name=, preserve keys |
| `CHARA/CHARADAT.BIN` | 130 u32 offsets, aliases and end sentinels, 120 records of 676 bytes | full and short names, 3 quote slots each. FACE64 and PILOT_INFO point to GIM images |
| `MAP/*.OTM` | OTSENSCENARI0005, 28 triples (base, stride, count) starting at 20 | objectives, scenario, title, armies, markers, deployed units and production names |
| `PSP_GAME/PARAM.SFO` | TITLE in UTF-8, storage 128 bytes | update length including NUL at 0xc8 when editing |

See `tools/fields.py` for field offsets and storage widths. Widths inferred from record boundaries and
padding are upper bounds. The runtime buffers and visible box widths still need testing. ITEMPARTS
record 202 fills the entire 128-byte description without a NUL. Some map objectives and production names
have stale bytes after the terminator, including a completely empty second objective in MAP908.
Retain these bytes on a no-op rebuild. Cross-check WARM, WEAPON and RF names together before editing.

## Font

guess: text goes through Sony libfont (`MODULE/LIBFONT.PRX`) with the console's firmware fonts; no font file is on
the disc. The EBOOT names `USRDIR/FONT/FONT.BIN.GZ`, which the disc does not have. Phase 5 confirms with a hook on
the draw call.

## Free space

Verified for MAIN.SD in phase 3. `iso9660.patch` appended a copy with 4,096 zero bytes and a 40-byte marker,
moving it from LBA 109856 to 799632. A PPSSPP cold boot into New Game stopped at the first VM step. The VM
reported the new size (1,908,585 bytes at obj+0x124) and the marker was present at the end of the buffer
pointed to by obj+0x114. Opening dialogue after 600 more frames is in `work/qa/growth/grown.png`.
Other loaders may have their own size or sector constraints. This test left all bytecode offsets unchanged.
