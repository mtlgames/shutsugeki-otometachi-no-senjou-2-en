# Shutsugeki!! Otometachi no Senjou 2 (PSP, ULJS00392) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `SKILL.md` in the directory `python tools/skill.py` prints; `python tools/skill.py <script>.py ...` runs a skill script). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Setup once per clone: `git config core.hooksPath tools/hooks`
- Build:    `python -X utf8 tools/build.py`  -> build/otometachi2_en.iso (checks the dump against `rom.sha1` first; written in phase 3)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/otometachi2_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke` (until phase 3: the ISO in `rom/`)
- Warp:     `python -X utf8 tools/debug/warp.py regen [NAME ...]` (rows in `tools/debug/scenes.tsv`; states in `work/states/<name>.ppst`); string viewer: `python -X utf8 tools/debug/warp.py view SCRIPT:OFFSET ...` (PPSSPP has no Lua); never ask the user to play to a scene
- Release:  `python -X utf8 tools/release.py` (patch + verify; written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/Shutsugeki Otometachi no Senjou 2.iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: PPSSPPHeadless QA fork qa-4 (`python -X utf8 tools/skill.py fetch_emu.py ppsspp-headless`, one install per machine); windowed PPSSPP v2.0.2 in `tools/ppsspp/` (`tools/ppsspp/SOURCE.txt`; gitignored). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The emulator limit (8 at once) is shared by every repo on this machine: `emu.py` waits for a slot. Run it in the background with `--timeout 3600` (the clock includes the wait); don't raise `EMU_SLOTS`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
