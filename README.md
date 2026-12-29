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
| Dialogue / story (all routes, sub-events, battle talk, tutorials) | Translated (34,832 strings; proportional dialogue font) |
| Menus, units, weapons, skills, parts, briefings, system messages | Translated |
| Title screen, UI graphics, tutorial slides | Translated (original Japanese title logo kept; no official English logo) |
| Opening movie song credits | Translated |
| Staff credits | Translated |

### Base ROM

- **Game:** Shutsugeki!! Otometachi no Senjou 2: Amakakeru Shougeki no Kizuna (Japan, ULJS00392)
- **Format:** PSP UMD ISO (unmodified dump)
- **Size:** 1,637,646,336 bytes
- **CRC32:** `B6B492A0`
- **MD5:** `b1a5b5abbec6041e57cab51c1c53020a`
- **SHA-1:** `d7567c7593ee3f4a3de59206da3d015898fcba6e`

### Testing and known issues

- **Tested in PPSSPP only** (PPSSPPHeadless QA fork qa-4 with hardware-like settings: signed `~PSP` EBOOT, no texture
  packs, no cheats). Real PSP / PS Vita (Adrenaline) hardware has not been tested.
- **Cold boot:** Start from a cold boot (not a savestate from the Japanese ISO or an older patch version).
- **Known issues / intentional trade-offs:**
  - The original Japanese title logo on the title screen, XMB `ICON0.PNG`, and opening movie is kept (no official English
    logo exists).
  - Terrain matrix stacked column headings and map footer use short terrain names (`Mtn`, `D.River`, `S.Frst`, etc.);
    the tutorial slides give the full names.
  - Military unit classifications use standard abbreviations (`MBT`, `IFV`, `APC`, `SAM`, `SPAAG`, `MRL`, `ASW`, `AEW`,
    `SP`) in narrow table columns; dialogue writes them out.
  - Two faction names are shortened to fit the 94 px battle HUD (`New Colom.`, `New Venez.`), and `夜間100%` is `Night Max`
    in the 68 px trait pill.
  - One Chapter 6 A2 battle line (`SLG/6_A2_SLG:5ecad`) displays Tsubasa's speaker plate where the scene appears to mean
    Tsukasa; this matches the original Japanese release and voice clip (`tubasa0020.wav`).
  - See [Issues](../../issues) for any later bug reports.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `gfx/` | Redrawn UI textures, tutorial slides, and staff credit cards. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game. The build and test suite also use `pytest`, `pyeboot`, `Pillow`,
`numpy`, `opencv-python`, and `ffmpeg`.

```sh
git clone https://github.com/mtlgames/shutsugeki-otometachi-no-senjou-2-en
cd shutsugeki-otometachi-no-senjou-2-en
# copy your dump to: rom/Shutsugeki Otometachi no Senjou 2.iso
#   (1,637,646,336 bytes, CRC32 B6B492A0, SHA-1 d7567c7593ee3f4a3de59206da3d015898fcba6e; see rom.sha1)
python -m pip install pytest pyeboot==0.3.0 pillow numpy opencv-python
python -X utf8 tools/build.py                          # -> build/otometachi2_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SystemSoft Alpha's and is included only
so the translation can be checked against it. Shutsugeki!! Otometachi no Senjou 2 is (c) SystemSoft Alpha; this
project is not affiliated with them.
Unofficial fan translation — do not share pre-patched ROMs or ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Corrections are very welcome.
