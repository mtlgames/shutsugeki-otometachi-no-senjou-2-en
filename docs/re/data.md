# Text outside the scripts, fonts, free space

## EBOOT - verified (`tools/elfx.py`)

- `PSP_GAME/SYSDIR/EBOOT.BIN` is `~PSP` encrypted; `pyeboot.decrypt(in, work/elf/EBOOT.ELF)` gives the ELF.
  Code segment vaddr 0 = file offset 0xC0. Relocations (type 0x700000A0) give every string xref (`elfx.py str|xref`).
- cp932 NUL-terminated strings in the data segment (0x23d000-0x2bd6d8): about 1,000 unique Japanese (title menu,
  confirmations, unit and weapon type names, help). The count includes some non-text bytes that decode as cp932;
  the extractor keeps only the referenced, readable ones.
- Pointers: 32-bit words and `lui`/`addiu` pairs, all listed in the relocations. A longer string can be moved and
  repointed (platform-psp.md §EBOOT).

## Data files (`USRDIR/DATA`, `RF`, `CHARA`, `RULE`) - verified by reading the bytes, formats not yet mapped

| File(s) | Kind | Japanese |
|---|---|---|
| `DATA/SLG/*.DAT` (57), `DATA/SYS/*.DAT` (12), `DATA/CHAR/*.DAT`, `DATA/INTER/*.DAT` | binary records, fixed-width cp932 name fields; some CSV tables | SLG and SYS: names, descriptions, map data |
| `DATA/EDIT/*.DAT, *.LST`, `RF/RFWEAPON.DAT` | CSV (cp932, CRLF) | weapon and unit names (column headers too: check which are shown) |
| `DATA/RULE/*.RUL`, `RULE/*.RUL` | `key=value` text | rule names; keys are probably parsed by name (guess): translate only what is drawn |
| `CHARA/*.BIN` | offset table + records and GIMs | ~170 strings (quotes, profiles) |
| `DATA/EDIT`, `SAVEDATA/*.BIN` | edit data, save icons | none seen in SAVEDATA |

Fixed-width fields are the tight limit (field width to be measured in phase 4); CSV and script text can grow.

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
