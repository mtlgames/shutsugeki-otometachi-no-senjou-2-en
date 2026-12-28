# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phases 0 and 1 passed 2026-12-29. No build yet.
- **Done:** repo setup; recon (`docs/re/`: scripts, data/EBOOT text, graphics survey), `tools/sd.py` (script
  container), `tools/elfx.py` (EBOOT strings, xrefs, disassembly), boot route to the title menu
  (`tools/routes/boot.txt`, about 1200 frames).
- **Next:** phase 2: warp to any scene and a string viewer. Start from the script VM (`docs/re/script.md`): label
  jump 0x1ff988, script load 0x1d6bc (path `DATA/SCRIPT/%s.SD`), `DBG FONT`/`WIN_SCRIPT_DEBUG` strings may mark a
  leftover debug menu (unchecked). PPSSPP has no Lua.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. The title menu is EBOOT font text.
- **Open bugs:** none.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - The opening movie's song credits are Japanese inside the video; default: re-encode them in English in phase 7.
