# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check is next. Phases 0-6 passed 2026-12-29.
- **Done, phases 0-5:** repo setup; recon (`docs/re/`), `tools/sd.py` (script container), `tools/elfx.py` (EBOOT), boot
  route (`tools/routes/boot.txt`); debug tool `tools/debug/warp.py` (30 scenes and a string viewer; `docs/re/script.md`
  §Script VM); byte-identical rebuild; extraction (`docs/re/extraction.md`); marker build and 45 measured layouts
  (`docs/re/marker.md`, `docs/boxes.tsv`).
- **Done, phase 6:** all 34,832 texts in English, 118 batches, each reviewed by codex; the story pass over 32 chapters
  (`work/qa/story/`). After the harness's phase 6 review failed, the changed chapters were reviewed again until all 32
  came back `ok` on the text as it stands, with no Critical or Important finding (verdicts are taken from those
  reports). 125 Minors are open in `docs/polish.md`; D9 rules on the one speaker plate. All graphics rows of `docs/re/graphics.md` redrawn (`tools/gfx.py`, `gfx/*.tsv`), the opening movie's
  song credits too (`tools/movie.py`). `tools/inject.py` also patches the weapon list's one-kanji cells, which the
  program builds in code; `tools/squeeze.py` draws unit and weapon names wider than their column narrower.
- **Build:** `tools/build.py` makes the full English ISO (308 text banks, 65 art files). The movie is encoded only when
  its tool or font changes (1-4 minutes), then taken from `work/pmf/en/`.
- **Next (phase 7):** replace the placeholder `check` in `docs/status.json` with one command: build, `batches.py check`
  and lint, control codes, and `romdiff.py` showing no writes outside the allowed ranges. Then look at the screens the
  text viewer cannot show.
- **To verify in the emulator:** the weapon list's 攻/全/防/直 cells; the four longest speaker plates (INTER/SUBEV:7cfa6
  and 1459c6, MAIN/MAIN:92130, SLG/5_B4_SLG:5e2b0); SLG/6_A2_SLG:5ecad shows Tsubasa's plate where the scene has Tsukasa
  (the original's own slip, D9); the tutorial slides and staff roll in place.
- **After any script edit:** `batches.py chapters`, then `qa_gate.py init` on `work/qa/story/manifest.tsv`; a changed
  chapter needs a new verdict in `work/qa/story/verdicts/`.
- **Not covered by the debug tool** (add when needed): battle results, full tutorial, EBOOT strings in the
  viewer, a persistent save editor. The inventory and gallery probes edit only the running game's RAM.
- **Boot notes:** circle confirms. Two system dialogs come before the title: the autosave notice, then "no system data,
  start anyway?" which defaults to No. Start skips the opening movie. Single mode: after START, answer "load army data
  from save?" with No.
- **Open risks:** The CSV growth crash of the marker build was avoided by shorter markers; its exact cause is still open.
  Full battles, other UI states and hardware remain unverified. No player saves needed.
- **Waiting on the user** (nothing blocks):
  - Keyboard input in the windowed emulator (`tools/ppsspp/`) is not tested (unattended run). Scripted input in the
    headless one works.
  - Staff names whose reading the game never gives were romanised by the most common reading: 高城みつ, 平山縁, 瑞沢渓,
    朝樹りさ, 東明弘, 古河徹人, 鈴森勘司, 深津智義, 小柳豊, 里森健士, 三田石成, 紅白棒. Correct any you know in
    `gfx/credits.tsv`. (増谷賢 and 東タカゴー are given in kana in the opening movie.)
