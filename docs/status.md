# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phases 0-4 passed 2026-12-29.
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
- **Next:** phase 5 (`references/pipeline.md` §Marker and §Width gate, `references/platform-psp.md`).
  Trace the font and renderer, implement marker insertion, measure each text group and run boxes.py.
  Preserve `build.identity` for the phase 3 test. Use `sd.inspect/rewrite` for script edits. Warp must read
  moved label offsets from the built scripts (currently uses `work/disc_x`). Check parser/display sharing,
  CSV name matching, asset paths and fixed buffers before growing fields. EBOOT has both UTF-8 and cp932.
- **Not covered by the debug tool** (add when needed): story (SLG script) battles and their results screens, gallery
  sub-screens, tutorial pages, save/load with data, EBOOT strings in the string viewer (it shows script strings), a
  save editor (no save is needed for the warps).
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. Single mode: after START, answer "load army data
  from save?" with No.
- **Open bugs:** none.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - The opening movie's song credits are Japanese inside the video; default: re-encode them in English in phase 7.
