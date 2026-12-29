# Visual-QA reviewer brief - Shutsugeki!! Otometachi no Senjou 2 (PSP)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- magenta: the space between and after the shots of a sheet. Many sheets show only the strip of the screen that matters;
- the title logo stays Japanese (D5). The game's own English art (SYSTEM, RESULT, PRODUCTION PHASE, OCCUPATION, slogans in
  the background) is the original's;
- a unit, weapon or army name drawn narrower than its neighbours: the game's columns are narrow, so long names are
  squeezed instead of shortened (D4). An issue only when it can't be read or touches the next column;
- the terrain matrix's stacked letters and short terrain names (D10); MBT, IFV, APC, SAM, MRL, ASW, AEW, SP (D11);
- the tests put texts where a normal game shows others: on names_*, weapons_*, unit_types, move_types, traits,
  compatible, armies, objectives, markers, map_status, matrix_rows, production, pilots_*, short_names, terrain and
  controls one text after the other stands in the same place, so it does not match the picture or the rest of the
  screen. On dialogs_* and notices_* "Commonwealth" and "99" stand for a name and a number, and questions and messages
  share the window with its Yes and No. Judge whether the text is whole, readable and inside its place;
- quotes_*: the speech bubble is drawn over a map for the test, so the button line covers its lowest pixels;
- capture_* and saves_*: the black Save and Load screens are the PSP's, drawn by the emulator;
- choice_*: the message under the options is the scene's last one;
- pictures_*: staff cards and tutorial slides one after the other. The slide "How the Game Flows" holds two thumbnails of
  the game whose letters are 4 px high: unreadable in any language, and left as they are, like the lettering inside the
  small game picture of "How to Rebuild" and "Buildings you can capture". One slide is an empty grey panel in the original
  too. The game draws slides at half size, so the labels of the terrain and unit tables are small in both languages: an
  issue only when a word is cut off, runs into another or can't be made out at all;
- messages_*: single messages out of their scene, so a sheet does not read as a conversation. The original splits long
  sentences over several messages: one may begin or end in the middle of a sentence, bracket or quote;
- checked against the original, which does the same: list entries sliding under the Funds panel and the top edge of the
  screen, settings sliding under the CONFIG banner and the button line, map names showing through "Select this map?",
  the pack selector (arrows and H/L/A/S squares) covering the unit list, values right-aligned in the settings' boxes,
  a first row left empty in "Dismiss them?", "Sell this?" and "Discard this?", and ": Seized!" (a name goes before it);
- lists whose entries are toured elsewhere: gallery scenes and tutorial lessons replay dialogue (every message of the
  game is compared letter by letter by `tools/debug/view.py`), parts on part_help_*, pilots on skill_help_*, units on
  units_* and database_*. "Part 225" and the like are the game's own unused entries;
- short_names_*: the test puts every name beside the widest portrait, so a first letter may stand on its hair. An issue
  only when a letter can't be read. reward_*: two short rows in a small bubble, so the second may hold a word or two;
- notices_*: the PSP's own dialog in the emulator's font, specks between its letters included. field_*: the cursor may
  stand on another unit than in the original's shot. A shout or a short closing sentence alone on a message's last row;
- skill_help_*: a circle alone is one of the original's empty skill numbers. ch_*: long sentences go on in the next box;
- C'wealth (Commonwealth) and American Continental Org. are shortened to fit their fields.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
