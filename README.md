# Shutsugeki!! Otometachi no Senjou 2 English translation

Unofficial English fan translation of **Shutsugeki!! Otometachi no Senjou 2: Amakakeru Shougeki no Kizuna**
(出撃!!乙女たちの戦場2〜天翔ける衝撃の絆〜; PSP, SystemSoft Alpha, 2011): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, items, skills, system messages | Not started |
| Title screen, logos, graphics with text | Not started |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game. The extraction tests also use pytest and pyeboot.

```sh
git clone https://github.com/mtlgames/shutsugeki-otometachi-no-senjou-2-en
cd shutsugeki-otometachi-no-senjou-2-en
# copy your dump to: rom/Shutsugeki Otometachi no Senjou 2.iso
#   (1637646336 bytes, SHA-1 d7567c7593ee3f4a3de59206da3d015898fcba6e; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/otometachi2_en.iso
python -m pip install pytest pyeboot==0.3.0
python -X utf8 tools/extract.py --out work/source      # optional fresh copy, see docs/re/extraction.md
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SystemSoft Alpha's and is included only
so the translation can be checked against it. Shutsugeki!! Otometachi no Senjou 2 is (c) SystemSoft Alpha; this
project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
