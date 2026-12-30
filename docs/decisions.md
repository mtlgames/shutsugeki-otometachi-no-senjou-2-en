# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 are the owner's standing answers for unattended runs, given in the harness prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. A web search on this date found no earlier English patch. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. Never run `gh release create`, never change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | codex (the harness's setting), through the skill's `review_agent.py`. |
| D8 | 2026-12-29 | Existing saves or savestates | none, list | None provided; build the debug tool. |
| D9 | 2026-12-29 | Speaker plate of SLG/6_A2_SLG:5ecad (silent "......") | keep Tsubasa, change to Tsukasa | Default set in an unattended run, not asked: keep Tsubasa. The original has ツバサ on the plate and plays Tsubasa's clip (`tubasa0020.wav`), so a changed plate would no longer match the voice. The scene reads as if Tsukasa were meant; that slip is the original's. |
| D10 | 2026-12-29 | Shortened terrain names (`DATA/EDIT/LAND.DAT`: Mtn, D.River, S.Farm, S.Wds, S.Frst, S.Mtn, F.Bog, TmpBrg, N-Plant and their numbered variants) | keep them, engine work for full names | Default set in an unattended run, not asked: keep them. The names are column headings one glyph wide in the terrain matrix (stacked letters, about 6 before the game flattens them: "Snowy Forest" would be 4 px a letter) and a 56 px field in the map footer. The two tutorial slides of the same matrix give the names in full, so they work as the key. |
| D11 | 2026-12-29 | Military abbreviations in tables and unit types (MBT, IFV, APC, SAM, SPAAG, MRL, ASW, AEW, SP) | keep, write out | Default set in an unattended run, not asked: keep them as unit designations (`glossary.md`, Weapons and units), since they are the usual English names and the written-out forms ("Surface-to-Air Missile Vehicle", 198 px) are far past the 109 px column. Dialogue that introduces a term writes it out. Everything else is in full: Antitank Missile, Mountain Infantry, Tank Destroyer, Assault Ship. |
| D12 | 2026-12-29 | Letter spacing of the dialogue | keep the 10 px grid of phase 5, proportional | Default set in an unattended run, not asked: proportional, with the letters at their own width (`tools/advfont.py`). On the grid every line read "T h a t  s h o t". Lines still break at 38 letters, the most the glyph texture holds. |
| D13 | 2026-12-30 | Publishing v1.0 | keep private, publish | Publish: the owner asked for it. Repo made public under mtlgames, release v1.0 created, then the disk cleaned. D6 still holds for unattended runs. |
| D14 | 2026-12-30 | 10 lines a later review found wrong (six pact prompts, `40/25mm Cannon` twice, one map title, one PMC name) | leave, fix and release, fix and wait | Fix and push, no release now: the lines go out with the game's next update. The owner first approved v1.0.1, then chose to wait when it turned out that the game never draws the six prompts (`docs/re/data.md`). The review's style remarks and gallery titles are not approved. The review's prompt wordings did not all fit `Commonwealth PMC`, the longest army name a map has (298 px box), so they name the target on line 1 and ask on line 2. |
