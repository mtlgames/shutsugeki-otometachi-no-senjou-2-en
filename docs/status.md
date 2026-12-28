# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Marker image boots, ADV engine spike working, width gate in progress. Phases 0-4 passed 2026-12-29.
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
- **Phase 5 work:** `python -X utf8 tools/marker.py build` made `build/marker.iso` with 343 banks,
  SHA-1 495134f101ad63658a0ed4b98723456fb136e967. Signed program round-trip and PPSSPP cold smoke passed.
  The 38 x 3 ADV grid, history and ASCII proofs are in `work/qa/marker/proof/`. The debug tool now reads
  labels from the image being run. Keep `build.identity` intact. See [marker.md](re/marker.md) for routes,
  renderer details, SAGE key and the CSV boolean that used to empty the unit list.
- **Next:** `python -X utf8 tools/marker.py check` reports nine groups without measurements. Complete `docs/boxes.tsv`
  using `tools/debug/probe.py`, split remaining interface variants by consumer, and enforce pixel and row
  budgets in addition to boxes.py. Do not start translation yet. Check for residual data: MAPINFO (WWII
  campaign), ANTHEM and BGMLIST have no filename in the program. Prove non-use before excluding.
  Check readers of Name= in class, prodef and prousr files. PARAM.SFO title is XMB metadata.
  Trace battle_quote (b5c60) and map_marker (try MAP100). See the formation and battle3 routes.
- **Not covered by the debug tool** (add when needed): battle results, full tutorial, EBOOT strings in the
  viewer, a persistent save editor. The inventory and gallery probes edit only the running game's RAM.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. Single mode: after START, answer "load army data
  from save?" with No.
- **Open bugs:** marker widths still overflow in some UI fields, including short pilot names, formation skill names,
  config rows and concatenated battle hints. A four-line SLG message needs reflow. The original CSV
  growth crash is avoided by shorter markers, its exact cause is still open. No player saves needed.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - The opening movie's song credits are Japanese inside the video; default: re-encode them in English in phase 7.
