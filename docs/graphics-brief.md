# Graphics brief - Shutsugeki!! Otometachi no Senjou 2 (PSP)

You redraw Japanese text drawn into textures (panels, buttons, table heads, slides, credits) in English for a fan patch.
Work only on the groups and keys named in your dispatch, one key at a time, each finished before the next. Do all the work
yourself; no subagents.

## Read first
1. `tools/gfx.py` lines 1 to 30: the table format. `gfx/briefing.tsv`: the pilot, copy its approach. `gfx/styles.tsv`.
2. `docs/re/graphics.md`: what each key is and which Japanese it holds.
3. `glossary.md` (section "Game interface" and the names you need). The game prints the same terms as text: search
   `work/tl/b007.txt`, `b008.txt`, `b010.txt` for the Japanese and use the English of the same number in `<batch>.out.tsv`.

## You may write only
`gfx/<group>.tsv` for your groups, and your own new rows in `gfx/<group>.styles.tsv` (same columns as `gfx/styles.tsv`,
new names only, prefixed with the group's name). Scratch images: `work/gfx/<group>/`. Don't edit `tools/`, `glossary.md`,
`gfx/styles.tsv` or another group's files; no build, no emulator, no commit. Use the file-write tool, never heredocs or
`sed -i`.

## How
1. See the original: `python -X utf8 tools/gfx.py show KEY` writes `gfx/out/<key>.jp.png`. Then a zoomed crop with a pixel
   ruler: `python -X utf8 tools/gfx_sheet.py work/gfx/<group>/x.png gfx/out/<key>.jp.png --cols 1 --zoom 3 --crop x,y,w,h`,
   and Read it. Crops of about 400x300 at zoom 3 are readable. Read every bit of Japanese in the texture.
2. Measure rects from the ruler. The Japanese has a dark outline or shadow 1 to 2 pixels past the strokes: include it.
3. Write the rows, run `python -X utf8 tools/gfx.py <group>`, look at a crop of `gfx/out/<key>.png`, fix, repeat until
   the run prints no problem lines, no Japanese or smear is left and every label reads at 1x.
- Several labels on one bar: clear the whole bar once with text `-`, then place labels with `keep`.
- Flat or striped panels: `row`, `col`, `#rrggbb`, `from:x,y`. Text over pictures: `art`.
- Match the original's fill, outline, size and position. Table cells: centre on the original label.
- The original palette is kept, so use colours that the texture already has.
- Full words first; squeeze or use the condensed font before shortening; two lines before an abbreviation.
- A label the game cuts out as its own sprite (buttons in several states, command names) must stay inside its original
  cell. The states of a button carry the same text in the same place.
- Digits, icons and lettering that is already English stay, except misspelt English (PIROT, DEFALT): correct it.

## Report (your final message, brief)
Per key: done or not and why; new terms (`JP -> EN`); shortened wordings; anything you need changed in shared code.
