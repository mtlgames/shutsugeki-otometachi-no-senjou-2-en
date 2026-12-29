# Playtester brief - Shutsugeki!! Otometachi no Senjou 2

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/otometachi2_en.iso`), a session dir of your own (`work/playtest/<name>`), and a goal. Optional:
  `--sav` or `--state` to start near the scene. A savestate from an older build can show stale or garbled text:
  when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/debug/play.py SESSION --rom build/otometachi2_en.iso --state work/states/<scene>.ppst --wait 60
python -X utf8 tools/debug/play.py SESSION circle --wait 60
python -X utf8 tools/debug/play.py SESSION circle circle circle circle circle circle --gap 150 --every 50 --wait 100
python -X utf8 tools/debug/play.py SESSION --back 2
```
Each call prints one PNG path (or contact sheets first when `--every` is used). Read the PNG(s), then decide the
next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- **PSP buttons:** `circle` (confirm / advance text), `cross` (cancel / back), `triangle` (info / unit sheet / hide
  text), `square` (system menu / wheel), `start` (skip movie / open turn or phase menu), `select`, `up`, `down`,
  `left`, `right`, `ltrigger`, `rtrigger`.
- One to four presses per call. Batch presses only on a screen you understand (e.g., advancing dialogue or moving a
  cursor in a known menu); on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 150` (or `120`) and `--every 50` (so no page goes
  unread; sheets of 12 frames each; read all of them). Size the batch to end inside the scene: extra presses run on
  into a choice or battle setup.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `square`, then `--back` and
  take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Shutsugeki!! Otometachi no Senjou 2, PSP)
- **Confirm / cancel:** `circle` confirms and advances dialogue; `cross` cancels; `start` skips the opening movie
  and opens the phase/turn menu on tactical maps; `square` opens the system menu in ADV and the command wheel on a
  selected unit on the map; `triangle` opens unit/terrain info on the map; `ltrigger`/`rtrigger` switch pages/tabs
  or cycle units.
- **Boot:** Two PSP firmware dialogs come before the title screen: autosave notice (`circle`), then "no system data,
  start anyway?" which defaults to No (`left`, `circle`), then the opening movie (`start` skips it).
- **Standing non-bugs (do not file):**
  - The Japanese game logo on the title screen and opening movie stays Japanese (D5).
  - The game's original English art (SYSTEM, RESULT, PRODUCTION PHASE, OCCUPATION, background slogans) is original.
  - Long unit/weapon/army names drawn slightly condensed/narrower to fit narrow columns (D4) — only report if
    unreadable or overlapping the next column.
  - Short terrain headings (`Mtn`, `D.River`, `S.Frst`, etc., D10), military abbreviations (`MBT`, `IFV`, `APC`,
    `SAM`, `SPAAG`, `MRL`, `ASW`, `AEW`, `SP`, D11), `C'wealth`, `New Colom.`, `New Venez.`, `Night Max`.
  - SLG/6_A2_SLG:5ecad showing Tsubasa's name plate (original game's slip matching the voice clip, D9).
  - PSP firmware Save/Load/Notice dialogs rendered by PPSSPP's system font.
  - Mid-typing / mid-fade frames on `--every` contact sheets when a later frame finishes the line cleanly.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.ppst`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
