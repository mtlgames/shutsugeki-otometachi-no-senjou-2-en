# Marker build and engine measurements

Use `python -X utf8 tools/marker.py build` from the repo root. This leaves both
the JSON and the normal build alone. The output is `build/marker.iso`. The
id/group/jp/en export is `work/marker.tsv`. Match a tag such as [UW6] in the
English column. Equipment uses matching tags across tables. Very short slots
carry the tail of the ID only. The marker is test data, never a release input.

`python -X utf8 tools/marker.py check` regenerates that export and calls
`boxes.py` against [the measured layouts](../boxes.tsv). Pixel rows need
project lint before translation. The stock tool only checks for proof images
on px rows. Shots are local, under work/qa/marker. Widths are in native 480x272
coordinates. Each row of dialogue includes a trailing LF in storage.

## ADV

The module imports sceLibFont at 23d8e4. Stopped at 23d438 and 23d430 during
the first message. The speaker string [UW5] arrived as UTF-16 at 14298 from
a9344 -> 14080. The general proportional texture builder 14d50 and older text
renderer 14080 both consult the font metrics. The ADV text is a separate path.
Original snapshots in limits/ show a 14-pixel grid and a hard cutoff after
27 Latin letters. Changing just the quad width and x stride left the same 27
letters in slim/full.png, and 46 letters overran the history scrollbar.

The message object constructor ec05c reserves a 512x512 texture and a grid of
3 rows of 55 cells at +1a60. ebbcc copies one line at a time via 1e4d00
(cp932 to Unicode, 192-byte destination), then calls 14568 with the row index.
It places glyphs a full font cell apart, before scaling. eb8e0 draws a quad
per occupied cell via 14b84. The grid capacity is larger than the texture.

[advfont.py](../../tools/advfont.py) doubles the texture row index and
starts a second strip at column 20. 14b84 samples the corresponding strip.
Both functions have just one caller. Each line must end after its LF.
There is no new allocation or relocation. Pack 38 printable ASCII characters
per line, at most 3 lines, even for narration. The display advances by 10 px.
The history pane also fits 38. The 4-line SLG message needs a split or reflow.
Use cp932 815f (＼) for a literal backslash in displayed English. The firmware
font maps byte 5c to yen. Keep paths and parser tokens unchanged.

## Data and controls

- Never mark the circle at EBOOT 28bdfc. 1164b8, 116e9c and 1176cc load
  this true token in the LAND, WARM and WEAPON readers. Changing it left the
  database empty (db/db.png) and selecting a row closed the emulator.
  Restoring the token repopulated the list and detail view (weapons/).
- Army and production names equal to SAGE are compared as keys, including
  5962c and 9db68. Without SAGE the import-army question disappears and the
  single battle route cancels deployment. Compare field/s.png and sortie/s.png.
- The first build with 16-byte unit, 12-byte weapon and 10-byte terrain
  tags crashed at 08808e00 before frame 200. Reproduced with unedited EBOOT,
  gone with CSV and rule edits omitted. Shorter tags boot. The exact buffer
  is unresolved. The probe sizes in marker.py are not safe translation limits.
- The gallery track menu reads 29680c -> 28187c etc. in EBOOT, not the names
  in BGMLIST or ANTHEM. SCGAL uses 3df08, stride 84, title at +40. The
  proof route writes indices 0..6 instead of locked row IDs in RAM at 3ead8.
  The original 28-byte tags lost their endings. 20 bytes survive.
- MAP900.OTM supplies the single list and briefing title, objective lines and
  scenario. Do not use those as proof for the distinct MAPINFO.DAT columns.
- The skill table loader is at 1b8f58. The skill accessor 194e64 indexes
  205-byte records at object+0xa6a08. 194e3c returns item records from
  +0x90370 with stride 360 in RAM (355 on disk). The detail builder f0e14
  reads skill help at f1f08 and part help at f20c4. The parts loader reads
  255 of the 256 records.

## Reproduce

Smoke with `python -X utf8 tools/skill.py emu.py build/marker.iso --out work/qa/marker/smoke --route tools/routes/boot.txt --shots 200,456 --smoke --timeout 3600`.

Run each line below after `python -X utf8 tools/debug/probe.py`.
A bare button taps for six frames. @ saves a shot. The map step warps
to the last message before an op4a map load, including the setup commands.
The choice step injects a real choice at the current wait, for display only.
The chapter load test reuses the save made by the preceding chapter run.

```
proof new "1300 -;@first;ascii;box full Christopher 38 3;box narrate - 38 3;up;@log;cross;choice INTER/MAP_SEL;circle;300 -;@choice"
chapter ch_1_00 "700 -;@first;square;200 -;@menu;circle;300 -;@save;circle;300 -;@confirm;left;circle;500 -;@result"
chapter load_menu "@load"
headings gallery "down;circle;200 -;gallery_rows;4 -;@titles"
extras gallery "down;down;circle;180 -;@music"
weapons new "1200 -;square;180 -;down;down;down;circle;240 -;@db;circle;200 -;@sub"
sortie single_maps "@maps;circle;150 -;@brief;circle;150 -;@army;circle;200 -;circle;200 -;cross;100 -;start;150 -;@s;right;circle;300 -;circle;300 -;circle;600 -;@map;triangle;@info;triangle;@stats"
gear new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;@p;triangle;180 -;cross;200 -;cross;200 -;@pilot"
skills new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;180 -;rtrigger;rtrigger;down;rtrigger;@r3"
details2 new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;180 -;down;triangle;circle;circle;@c"
parts new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;part_detail;200 -;circle;circle;@c2"
stock2 new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;200 -;circle;200 -;inventory;300 -;@slots;circle;200 -;@select"
battle3 new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;180 -;start;180 -;circle;900 -;@map;rtrigger;@unit"
```

The inventory command catches the 1128e4 count getter during list
construction and gives two of each part 1..254 in working RAM. The
part_detail command stops at f1fa8 and puts part 1 into the equipment
view. Neither modifies the disc or a save. The short name at battle3/unit
overlaps the portrait. Limit to 90px or widen the background. The three
CHARADAT quote slots are at +134/+174/+1b4 hex in the expanded record
(1ba034). Getter 1956b8 has one direct caller at b5c60.

## Unresolved data

The strings mapinfo, bgmlist and anthem.lst are absent, ignoring case,
from the ELF (including UTF-16) and the unpacked DAT, LST, SD, PRX, OTM and
RUL files (byte search). MAPINFO describes a WWII campaign. None of its map
titles match the OTM titles. BGMLIST and ANTHEM start with BELIEVE ME!!
while the gallery starts with 僕らの旅. There are no references from other
JSON banks into these 3,702 rows. They remain in the marker test until
runtime use is settled. The preset readers at 11874c and 118b48 run during
startup. Check whether those preset names have a UI consumer.

The interface catch-all currently includes e.g. the configuration screen
(`rul/initial.png` and `rul/r.png`), the movement matrix (`menu/info.png`),
and database and stat strings (`weapons/db.png`, `weapons/sub.png`).
The database type column still shows 戦闘機 while the detail view shows
[1P5F]. Separate the display path from the literal used for CSV comparisons.
