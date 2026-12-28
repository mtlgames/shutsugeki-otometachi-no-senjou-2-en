# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (Setup) passed 2026-12-29. No build yet.
- **Done:** repo wiring (hash of the dump, pre-commit check, guard hook seen blocking in the session), owner's rulings
  (`docs/decisions.md`), emulator, boot route to the title menu (`tools/routes/boot.txt`, about 1200 frames).
- **Next:** phase 1. Start from the first look at the disc in `docs/re/README.md`: loose files, plain Shift-JIS
  `MoesenDX Script 1.00` scripts, encrypted EBOOT, graphics in GIM and `IMAGE/UI/*.BIN`.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. The title menu is graphics or font text (not
  checked which), and has a Gallery, Single Mode, Tutorial and Download entry besides New/Load/Config.
- **Open bugs:** none.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
