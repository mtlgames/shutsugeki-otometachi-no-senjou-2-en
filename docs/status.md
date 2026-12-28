# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Phases 0-3 passed 2026-12-29.
- **Done:** repo setup; recon (`docs/re/`), `tools/sd.py` (script container), `tools/elfx.py` (EBOOT), boot route
  (`tools/routes/boot.txt`); debug tool `tools/debug/warp.py` (30 scenes: all ADV chapter starts and ending,
  intermission, title menus, single-mode battle and its system menu, string viewer; `docs/re/script.md` §Script VM).
  Phase 3 rebuilt all 20,138 files byte-identically, including all 255 script label tables. The original signed
  EBOOT and script bytecode are unchanged. PPSSPP smoke reached the title (`work/qa/smoke/final.png`). A separate
  cold boot loaded a larger, relocated MAIN.SD and reached the opening dialogue (`docs/re/data.md` §Free space).
- **Next:** phase 4 (`references/pipeline.md` §Extract). Map the script VM operands and jumps, data fields and
  EBOOT strings. Prove codec round trips and text coverage against the original. Keep `build.identity` available
  for the disc test when adding translation edits.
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
