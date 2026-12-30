# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. v1.0 published 2026-12-30: https://github.com/mtlgames/shutsugeki-otometachi-no-senjou-2-en/releases/tag/v1.0
  (repo public). Disk cleaned after it with the skill's `clean.py`: before new work run `tools/build.py`, and
  `tools/skill.py fetch_emu.py ppsspp-headless` for the emulator if it is missing. `qa_gate.py check` calls every tour
  sheet STALE while `build/otometachi2_en.iso` is missing; the exact v1.0 image is `xdelta3 -d -B 1637646336 -s rom/<dump>
  release/<patch>.xdelta build/otometachi2_en.iso`. Phases 0-7 passed 2026-12-29, phases 8-9 2026-12-30.
- **Done, phases 0-5:** repo setup; recon (`docs/re/`), `tools/sd.py` (script container), `tools/elfx.py` (EBOOT), boot
  route (`tools/routes/boot.txt`); debug tool `tools/debug/warp.py` (30 scenes and a string viewer; `docs/re/script.md`
  §Script VM); byte-identical rebuild; extraction (`docs/re/extraction.md`); marker build and 45 measured layouts
  (`docs/re/marker.md`, `docs/boxes.tsv`).
- **Done, phase 6:** all 34,832 texts in English, 118 batches, each reviewed by codex; the story pass over 32 chapters
  (`work/qa/story/`). After each of the harness's two failed phase 6 reviews, the changed chapters were reviewed again
  until all 32 came back `ok` on the text as it stands, with no Critical or Important finding (verdicts are taken from
  those reports). D9 rules on the one speaker plate, D10 and D11 on what stays
  shortened. All graphics rows of `docs/re/graphics.md` redrawn (`tools/gfx.py`, `gfx/*.tsv`), the opening movie's
  song credits too (`tools/movie.py`). The terrain matrix's captions are in full (the game narrows wide ones itself;
  seen in the emulator, all four pages). `tools/inject.py` also patches the weapon list's one-kanji cells, which the
  program builds in code; `tools/squeeze.py` draws unit and weapon names wider than their column narrower.
- **Build:** `tools/build.py` makes the full English ISO (308 text banks, 65 art files). The movie is encoded only when
  its tool or font changes (1-4 minutes), then taken from `work/pmf/en/`.
- **Done, phase 7:** `docs/polish.md` fully ticked (136 Minors applied; 124 from the closing review kept, reason
  there). The harness's phase 7 review then failed (4 Important), all fixed: the gallery cut titles at 21 characters and
  the status line under every screen at 63 (engine patches, `docs/re/marker.md` §Renderers); the width lint now uses
  measured limits only, fills printf codes with their widest values and checks joined footers; `tools/check.py` runs the
  validator and `tests/test_english.py` (builds and reads back the English; the pre-commit check now takes ~2 minutes);
  `build.check_disc` compares the image with a layout planned from the original.
  Its second review failed (3 Important), all fixed: settings labels are drawn 112 px at most (`tools/squeeze.py`,
  every row checked in the emulator); `tests/test_english.py` takes what the disc must hold from `script/` alone, scans
  for Japanese left anywhere in the built text, runs `boxes.py` and has a dropped-line negative test; the format-code
  check parses the whole printf format on rows the program formats.
  Minors left from it: `[Allied Bldgs]`/`Reinf./Repair` (Rule Settings); short last lines; no branch-target scan for the
  code patches.
- **Left from that review (Minor):** `New Colom.`/`New Venez.` (battle HUD, 94 px) are unrecorded shortenings; very short
  last rows in some message boxes are not flagged.
  Its third review (1 Important) is fixed too: `tests/test_english.py` lets Japanese stay in the program only at its own
  address, scans every script and table byte outside the parsed strings, and has the reviewer's case as a negative test.
- **Done, phase 8:** the whole tour is `tools/debug/menus.tsv` (rows), shot and laid out by `tools/tour.py`; every message
  of the game is drawn by the game itself and compared letter by letter by `tools/debug/view.py check`. One command is the
  phase's check: `tools/tour.py passed` (messages, text coverage, centred boxes, codex verdicts, boot). Nine strings can't
  be reached (`docs/text_unshown.tsv`). Codex passed 291 of the 302 sheets; the last 11 (tiny lettering on tutorial
  slides, the longest names in a dialog) were ruled by hand beside the original, reasons in `work/qa/verdicts/hand.tsv`.
  SLG/6_A2_SLG:5ecad shows Tsubasa's plate where the scene has Tsukasa: the
  original's own slip (D9).
- **After any change that shows:** `build.py`, `tour.py shoot NAME ...` for the rows it touches, `tour.py sheets`,
  `qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png"`, `vqa.py codex` on `qa_gate.py todo`'s chunks
  (`--brief docs/visual-qa-brief.md --glossary glossary.md --jp work/qa/tour_jp --passes 2`), `tour.py passed`.
- **Done, phase 9:** agent playtesters covered boot/config/tutorial/gallery, new game, intermission, single-mode battle,
  system menus, ending, and all 22 chapter openings (`work/playtest/`, `tools/debug/play.py`, `docs/playtester-brief.md`).
  Two findings filed in `docs/bugs.md`, both resolved (intermission `Ugh..` confirmed false alarm on 3x crop; `ch_7_A2`
  `MAIN/MAIN:11bbb2` mid-sentence page split fixed and `12_CH_7_A2` story pass re-reviewed `ok` by codex; all 33,484
  distinct messages verified by `view.py read`; `ch_7_A2` re-toured and re-reviewed `ok` by codex in 2 passes; unchanged
  tour sheets waived for build `0490ba96`; `qa_gate.py scope` lists 0 scenes). 4 page screenshots committed in
  `docs/screenshots/`; `README.md` and `docs/release/README.md` populated with base ISO hashes, translation status, and
  known trade-offs. `python -X utf8 tools/release.py --version 1.0 --force` exited 0: built `build/otometachi2_en.iso`
  (1,655,975,936 bytes, CRC32 `855EC2FB`, SHA-1 `0490ba965991a309074194a5f72dfb7c3f1c550d`), verified xdelta3 patch
  `release/Shutsugeki_Otometachi_no_Senjou_2_EN_v1.0.xdelta` (6,531,456 bytes, SHA-1
  `2268ee183bb0d385b720f8f0a4711f37f486fc83`; re-applied byte-identical; `patchaudit.py` ok, 8.5 MB carried, no original
  data), and packaged `release/Shutsugeki_Otometachi_no_Senjou_2_EN_v1.0.zip` (6,535,286 bytes, SHA-1
  `7f6e41ba035c60de07fc63bd1396f80a21a743e3`).
- **Waiting for the next release (D14):** 10 lines corrected after v1.0, on main but in no release; the owner wants them to
  go out with the game's next update, not alone.
  A player can see 3 of them: `DATA/SLG/WARM.DAT:86e` `40/25mm Cannon`, `MAP/MAP724.OTM:423d`
  `Finale!! To a Sky Without Sadness!`, `DATA/SLG/PRODUCTTYPE.DAT:f77a` `Soviet-Backed PMC` (also in MAP100 and MAP908).
  `DATA/EDIT/WARM.DAT:864` is the same cannon in a table the program never names (it opens `Data\SLG\warm.dat`); its
  English also goes into `RF/RFWEAPON.DAT`, not seen on screen. The other 6 are the pact prompts `SYSDIR/EBOOT.BIN:28ce08`, `28cea0`, `28cf38`, `28cfd8`, `28d020`,
  `28d078`, which the original game never draws (`docs/re/data.md`): don't promise them in a changelog.
  - Seen on screen 2026-12-30, build `e6fa710c`, from a cold boot: the map title (briefing of MAP724, two pages), the cannon
    (unit list, AC-130 Spectre) and the PMC (unit list, production filter in the footer).
  - Passed on that build: `check.py`, `jp_left`, `boxes`, `debug_off`, `textcover.py`, `tour.py centred`, `view.py check`,
    smoke. Against v1.0 only these lines and their copies differ (file by file, the program string by string).
  - Still to see: `Soviet-Backed PMC` in play on MAP100 and MAP908, and the cannon's name from `RF/RFWEAPON.DAT`, if the
    game shows it at all. The six prompts can't be seen.
  - Left for the release itself: the tour. 19 sheets ran on this build, 283 are from v1.0, so `qa_gate.py check` calls them
    STALE (their verdicts are all `ok`). The frames of v1.0's tour are deleted: `tour.py sheets` drops every sheet whose
    row was not shot again, so copy `work/qa/tour` first or shoot every row. Then `release.py`, README and version.
- **Next:** player bug reports (`gh issue list --label bug`); owner playtest, real PSP / Vita hardware if desired.
- **After any script edit:** `batches.py chapters`, `review.py story NAME ...` for the changed chapters, then
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then the new verdict lines
  (`NAME<TAB>ok<TAB>note`) in `work/qa/story/verdicts/`: a verdict older than the init doesn't count.
- **Not covered by the debug tool** (add when needed): the tutorial played through, a persistent save editor. The inventory and gallery probes edit only the running game's RAM.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. Single mode: after START, answer "load army data
  from save?" with No.
- **Open risks:** The CSV growth crash of the marker build was avoided by shorter markers; its exact cause is still open.
  Full battles, other UI states and hardware remain unverified. No player saves needed.
- **Waiting on the user** (nothing blocks):
  - D10: terrain names stay shortened in the matrix's stacked column headings and the map footer (Mtn, S.Frst, D.River).
    D11: military abbreviations stay in tables and unit types (MBT, SAM, APC). Say so if you want either in full.
  - The battle HUD's `New Colom.` and `New Venez.` shorten two faction names (the portrait leaves 94 px).
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - Staff names whose reading the game never gives were romanised by the most common reading: 高城みつ, 平山縁, 瑞沢渓,
    朝樹りさ, 東明弘, 古河徹人, 鈴森勘司, 深津智義, 小柳豊, 里森健士, 三田石成, 紅白棒. Correct any you know in
    `gfx/credits.tsv`. (増谷賢 and 東タカゴー are given in kana in the opening movie.)
