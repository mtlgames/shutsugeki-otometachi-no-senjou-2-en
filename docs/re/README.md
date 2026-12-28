# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

- `script.md`: `.SD` scripts (container, encoding, interpreter, text volume).
- `extraction.md`: phase 4 source format, coverage and data exclusions.
- `data.md`: EBOOT and data-file text, pointers, font, free space.
- [marker.md](marker.md) covers the ADV renderer, data probes and measurement routes.
- `graphics.md`: graphics-text survey.

## First look at the disc (phase 0; paths under `PSP_GAME/`)

- verified (disc listing, `python -X utf8 tools/skill.py iso9660.py list ISO`): 20,138 loose files, no CPK archive.
  Most are voice (`USRDIR/VOICE/*/*.AT3`). `SYSDIR/EBOOT.BIN` is `~PSP` encrypted and `BOOT.BIN` is all zeros.
- verified (header read, strings decoded as cp932): `USRDIR/DATA/SCRIPT/**/*.SD` (255 files, 59 MB) start with
  `MoesenDX Script 1.00` and hold plain Shift-JIS, e.g. `MAIN/MAIN.SD` 0x11bd "プロローグ：第１話「手厚い歓迎」". Each
  INTER and SLG file looked at (one of each) is over 400 KB and has the same first string (トムキャットを入手。), so
  - guess: a large common block is repeated in every one of them.
- verified (same way): `USRDIR/DATA/SYS/BGMLIST.DAT` and `DATA/EDIT/ANTHEM.LST` hold Shift-JIS song titles.
- guess: text is drawn through `USRDIR/MODULE/LIBFONT.PRX` (Sony's libfont), as no font file is on the disc by name.
- Graphics to survey: loose `.GIM` under `USRDIR/IMAGE` and `USRDIR/CHARA`, and `USRDIR/IMAGE/UI/*.BIN`, which start
  with what looks like an offset table (guess). One movie: `USRDIR/MOVIE/OTOSEN.PMF`.
