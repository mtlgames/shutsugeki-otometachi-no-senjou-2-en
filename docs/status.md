# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics redraws next. Phases 0-5 passed 2026-12-29.
- **Done:** repo setup; recon (`docs/re/`), `tools/sd.py` (script container), `tools/elfx.py` (EBOOT), boot route
  (`tools/routes/boot.txt`); debug tool `tools/debug/warp.py` (30 scenes: all ADV chapter starts and ending,
  intermission, title menus, single-mode battle and its system menu, string viewer; `docs/re/script.md` §Script VM).
  Phase 3 rebuilt all 20,138 files byte-identically, including all 255 script label tables. The original signed
  EBOOT and script bytecode are unchanged. PPSSPP smoke reached the title (`work/qa/smoke/final.png`). A separate
  cold boot loaded a larger, relocated MAIN.SD and reached the opening dialogue (`docs/re/data.md` §Free space).
  Phase 4 extracted 345 JSON banks, 35,844 independent translation IDs. `tests/test_extract.py` checked the
  original disc, full script walks, relocation, text coverage, byte round trips and committed source fields.
  A cold boot after shifting MAIN's start by 3,009 bytes reached the edited line (`work/qa/relocate/first.png`).
  See `docs/re/extraction.md`, `script.md` and `data.md` for formats and exclusions. No translation edits yet.
- **Phase 5:** `build/marker.iso` built 2026-12-29 09:35:46 local, SHA-1
  a180e7ebe15164b0c90890333b1861867537974d. PPSSPP cold smoke passed in 4.0s, 1,194 frames.
  `python -X utf8 tools/marker.py check` verified 308 banks including signed EBOOT, 45 layouts and
  zero boxes.py problems. ADV, history and printable ASCII shots are under `work/qa/marker/finaladv/`.
  See [marker.md](re/marker.md) for routes, exclusions, parser keys, database and engine changes.
- **Next:** Prepare phase 6 batches and glossary using `tools/layout.py` and `docs/boxes.tsv`.
  Update the pending phase 6 command to cover all translation, review and graphics gates.
  Preserve SAGE and shared equipment keys, include the SFO title separately and reflow the entire
  four-line SLG/CHAPTER1_00_SLG:68a63 into three rows. See `sd.rewrite(messages=...)`.
  Keep the identity build intact. The marker ISO is test data only.
- **Not covered by the debug tool** (add when needed): battle results, full tutorial, EBOOT strings in the
  viewer, a persistent save editor. The inventory and gallery probes edit only the running game's RAM.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. Single mode: after START, answer "load army data
  from save?" with No.
- **Open risks:** The CSV growth crash is avoided by shorter markers. Its exact cause is still open.
  Measure proportional English and expanded formats at insertion. The gate covers the extracted groups
  and observed layouts. The reward and combat captions used native draw calls over a live map.
  Full battles, other UI states and hardware remain unverified. No player saves needed.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - The opening movie's song credits are Japanese inside the video; default: re-encode them in English in phase 7.
