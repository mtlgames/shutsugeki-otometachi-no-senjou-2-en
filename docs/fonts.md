# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release. The four files are byte-identical to the ones in the
upstream archives named here (checked 2026-12-29).

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/LiberationSans-Bold.ttf | https://github.com/liberationfonts/liberation-fonts, 2.1.5 (`liberation-fonts-ttf-2.1.5.tar.gz`) | SIL OFL 1.1 (`fonts/OFL-Liberation.txt`) | yes, as rendered glyphs | redrawn graphics (`gfx/*.styles.tsv`: `sans-b`), opening movie credits (`tools/movie.py`) | none |
| fonts/LiberationSans-Regular.ttf | same archive | SIL OFL 1.1 | yes, as rendered glyphs | redrawn graphics (`sans`) | none |
| fonts/LiberationSans-BoldItalic.ttf | same archive | SIL OFL 1.1 | yes, as rendered glyphs | redrawn graphics: room labels (`misc-room`) | none |
| fonts/LiberationSansNarrow-Bold.ttf | https://github.com/liberationfonts/liberation-sans-narrow, 1.07.5 (`liberation-narrow-fonts-ttf-1.07.5.tar.gz`) | Liberation Font License: GPL 2 with a font exception (`fonts/LiberationSansNarrow-AGREEMENT.txt`, `-LICENSE.txt`) | yes, as rendered glyphs | redrawn graphics: tables, menus, narrow labels (`sans-cond-b`) | none |
| `PIXEL` in tools/gfx.py | drawn for this project | same as the repo | yes | headings of 5 pixels on tutorial slides 1289, 1292, 1293 | - |

The game's running text uses its own font on the disc (`PSP_GAME/USRDIR/FONT/FONT.BIN.GZ`), which the patch neither
contains nor changes. `tools/font_widths.json` holds its letter widths as the running game reports them
(`tools/debug/view.py widths`).
