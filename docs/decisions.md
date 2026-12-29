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
