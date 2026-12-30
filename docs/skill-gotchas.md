# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-psp.md` §Font: ULJS00392 compares part names at 111f20 and 196ed4. Keep comparison literals synchronized with displayed part names, even when the UI and key strings have separate addresses.
- `references/emulator-qa.md` §PPSSPP: after injecting a single native draw, capture several frames. ULJS00392's reward and caption windows appeared two frames after submission.

- `references/emulator-qa.md` §PPSSPP: `Run.press` silently ignores unknown button names. Use `ltrigger`/`rtrigger` or validate against `psp.BUTTONS` before sending.
- `references/platform-psp.md` §Font: ULJS00392's 55-column grid still cut at 27 because each unscaled glyph occupied about 19 pixels of a 512px texture. Pack the texture and update UVs as well as the on-screen advance.
- `references/pipeline.md` §Marker: `[10]` becomes byte 10 hex in tbl.py. Pad two-digit hex tags to three digits.

- `references/platform-psp.md` §EBOOT: ULJS00392 mixes UTF-8 save prompts with cp932 UI strings. Scan both, and decode at relocation targets even when the preceding byte is nonzero (e.g. 0x281264).
- `references/pipeline.md` §Extract: some MoesenDX label offsets point directly to chapter text after opcode 6b. Validate those separately from executable jump targets.
- `references/emulator-qa.md` §PPSSPP: a game call that reads a file yields, so a breakpoint in a per-frame routine hits before it returns; wait on the call's return address (`ra`) instead.
- `references/emulator-qa.md` §PPSSPP: `psp.py` starts its `--timeout` clock before it waits for a machine-wide emulator slot (`t_start` is set before `Run()`), so a PSP run that queues longer than the timeout is killed with exit 124 after its first step, with no shots. The summary line still says "shots N" (the planned count). Pass a long `--timeout` (3600) on a busy machine; the fix is to start the clock once the slot is taken.
- `references/emulator-qa.md` §Agent playtest: `play.py` calls `emu.py` without `--timeout`, inheriting the 300 s default and hitting the `psp.py` slot-wait timeout bug on busy machines; `tools/debug/play.py` wraps it with `--timeout 3600`.
- `references/emulator-qa.md` §PPSSPP: loading a `.ppst` savestate with `--state` into a fresh `--memstick` bypasses the game's startup unpack of its `flash0/font` into `<memstick>/PSP/NAND/flash0/font`, so `sceFontGetCharInfo` returns `0x80460007` (blank ADV text/backlog and NULL-deref SIGSEGV in menus; PPSSPP's bundled `assets/flash0/font/jpn0.pgf` differs and garbles glyphs); `tools/debug/play.py` seeds `PSP/NAND/flash0/font` from a cold-booted memstick first.
- `references/translation.md` §Story pass: `qa_gate.py verdict` on a TSV report (`ASSESSMENT<TAB>ok<TAB>...`) writes `ASSESSMENT` as the sheet id, so the verdict counts for no chapter; and a verdict older than the last `init` doesn't count. Run `init` first, then write `<chapter><TAB>ok<TAB>note`.
- `references/pipeline.md` §Width gate: a probe string shows a window's width, not the engine's character or texture caps (a 63-character stack buffer and a 21-character in-place conversion both passed the gate). Read the draw path, or screenshot the longest real string.
- `references/translation.md` §Review: applying a reviewer's Minor rewordings in bulk (136) brought in 5 new Important errors, and each fresh story pass raises ~120 new Minors; apply Minors during batch review, and rule the last round's as kept.
- `references/emulator-qa.md` §Text coverage: a tour row that puts program texts one after the other into some message box counts them as shown, but proves only that they fit. Here six prompts passed that way although the original never draws them (its message box is `return 0`). Follow the call after the text's reference to a draw routine before calling a prompt visible.
