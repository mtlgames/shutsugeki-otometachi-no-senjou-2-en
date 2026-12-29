# Marker build and engine measurements

Use `python -X utf8 tools/marker.py build` from the repo root. This leaves both
the JSON and the normal build alone. The output is `build/marker.iso`. The
id/group/jp/en export is `work/marker.tsv`. Match a tag such as [UW6] in the
English column. Equipment uses matching tags across tables. Very short slots
carry the tail of the ID only. The marker is test data, never a release input.

`python -X utf8 tools/marker.py check` regenerates that export and calls
`boxes.py` against [the measured layouts](../boxes.tsv). It verifies the 308
edited banks against fresh edits, including the signed program's contents.
[layout.py](../../tools/layout.py) checks marker lengths, row counts,
pixel estimates and format signatures. The 45 layouts cover 85,902 rows
plus 51,659 history uses. PARAM.SFO is separate XMB metadata. Its UTF-8
title, length and NUL are verified in the image. PPSSPPHeadless has no XMB.

Shots are local under work/qa/marker, measured at 480x272. Only the ADV
grid has an exact constant advance. The UI averages describe the probe
alphabet. Measure the actual translations in the proportional font, including
substitutions and joined prompts. Each shot proves a representative layout.
Other states and error paths need their own tests during translation QA.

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
per line, at most 3 lines, even for narration. The display is proportional
since phase 8 (the marker shots have a 10 px grid): a line may be 380 px wide
(`fit.places`).
The history pane also fits 38. The marker for SLG/CHAPTER1_00_SLG:68a63
uses three rows. Translate the whole four-line source into three lines.
`sd.rewrite(..., messages={first_slot: lines})` updates the count and all
operands together before relocating labels and jumps.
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

## Renderers (measured on the English build)

- Gallery titles: the loader (30a3c) converted them to UTF-16 inside the 44-byte record field, 21 characters.
  `inject.gallery_titles` keeps cp932 there and converts in 3df08's stack buffer.
- The line under every screen (set a2224, draw a2104): a 128-byte UTF-16 buffer, 63 characters.
  `squeeze.status_line` makes it 256 and narrows past 470px. Its text texture ends at 1024 font pixels.
- `eef68` (skill and part descriptions) starts a new line at every ` [`.
- Confirm windows and campaign briefings neither wrap nor scale. The briefing banner title draws at 0.89 of the
  font, narrower than the Single list's 1.04.
- A string built with printf is checked with `text.VALUES`; lines joined from several are in `text.FOOTERS`.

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

## Width gate routes

Run these after `python -X utf8 tools/debug/probe.py`. The fit shots were
taken before restoring three unused diagnostics at 283af8..283b6c. The
final shots and smoke use the final signed build. The gallery, database
and formation routes can also be run against the final image.

```
finaladv new "1300 -;@first;ascii;box full Christopher 38 3;box narrate - 38 3;up;@log;cross;choice INTER/MAP_SEL;circle;300 -;@choice"
finalsingle single_maps "@maps;circle;150 -;@brief;circle;150 -;@army;circle;200 -;circle;200 -;cross;100 -;start;150 -;@s;right;circle;300 -;circle;300 -;circle;600 -;@map;triangle;@info;triangle;@stats;caption"
finalfield new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;180 -;start;180 -;circle;900 -;@map;r;@unit;190 right;45 up;30 -;@flag;triangle;@info;triangle;@stats;reward"
fitcfg config "@page;r;@audio;r;@map;r;r;@rules"
fitlesson tutorial "@menu"
fitgallery gallery "down;down;circle;180 -;@music;cross;180 -;up;circle;180 -;gallery_rows;8 -;@titles"
fitmatrix new "1200 -;square;180 -;down;down;down;down;circle;240 -;@matrix;circle;120 -;@info"
fitdb new "1200 -;square;180 -;@menu;down;down;down;circle;240 -;@db;circle;200 -;@sub;circle;@more"
fitmap new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;start;180 -;r;r;down;r;@skill;l;l;l;triangle;circle;circle;@detail"
fitparts new "map MAP100.OTM;1000 -;circle;600 -;circle;500 -;1800 mash;300 -;part_detail;200 -;circle;circle;@parts"
```

The last steps caption and reward are debugger calls to the native draw
paths over a live map. For reward, construct GWinReward and load its art
and first message via c28d4, skip the absent results parent and make the
window visible for c2c3c. For caption, load RF/TEX.BIN, convert its relative
pointers with d7dc, give 14d50 the first CHARADAT quote and draw b7714 at
full opacity. b77fc scales runs longer than 252px. These shots measure the
actual windows, without playing a battle to completion. Use the second
numbered frame (suffix 2), allowing for PSP display buffering.

## Translation scope and shared keys

The strings mapinfo, bgmlist and anthem.lst are absent, ignoring case,
from the ELF (including UTF-16) and the unpacked DAT, LST, SD, PRX, OTM and
RUL files (byte search). MAPINFO describes a WWII campaign. None of its map
titles match the OTM titles. BGMLIST and ANTHEM start with BELIEVE ME!!
while the gallery starts with 僕らの旅. There are no references from other
JSON banks into these 3,702 rows. Test the stems against the original
executable and data in tests/test_marker.py. The dynamic %s.dat at 788f4
reads Data/SLG. The gallery uses EBOOT and the map list reads OTM. Treat
the three unreferenced banks as residual data. Retain the source inventory
so a later runtime finding can reopen any exclusion.

The preset loaders copy Name= into the record headers. All five CLASS
consumers at 7b18, 316d4, 8e624, 9090c and faf50 skip the first 0x60.
All six callers of 112efc (5953c, ca42c, 19b18c, 1b11a0, 1b18b0 and
1baf2c) read +0xc0, skipping the PRODEF/PROUSR names. The visible choices
come from 284eb8 onward and 288118 onward. Leave the 32 preset names alone.

Use layout.groups for in-game rows. An empty tuple excludes the field
from window fitting. Keep the SFO title in the translation. Other exclusions
include the font name, old desktop strings, debug output, event diagnostics
and comparison keys. For example 74fec, 75030 and 7506c only format into
a stack buffer before returning. 18ff8 (AI priorities) is an empty function.

The list getter 10e4e8 and parser 1176a0 shared the type array 29e7c8.
Redirect just the getter to 29d318 like f0e58 in the detail screen.
The first 57 types match. The trailing empty parser placeholders have no
detail names. Compare fitdb/db and fitdb/sub for the same [1P5F].

111f20, 111fb0 and 196e74 onward compare part names to executable
literals. Keep identical English for all 37 matched copies. Three orphan
keys (28e28c, 28e318, 28e350) stay untouched. Also link 28e3d4 to the
production name 日防. The marker respects the smallest byte slot.
Relocate the EBOOT copy if needed.
