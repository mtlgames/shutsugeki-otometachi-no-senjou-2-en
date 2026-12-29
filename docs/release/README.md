# Shutsugeki!! Otometachi no Senjou 2 - English Translation v{VERSION}

Unofficial English fan translation of **Shutsugeki!! Otometachi no Senjou 2: Amakakeru Shougeki no Kizuna**
(出撃!!乙女たちの戦場2〜天翔ける衝撃の絆〜; PSP, ULJS00392, SystemSoft Alpha, 2011).

This release contains **only an xdelta3 patch** and no copyrighted game data. Do not share pre-patched ISOs.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (all routes, sub-events, battle talk, tutorials) | Translated (34,832 strings; proportional dialogue font) |
| Menus, units, weapons, skills, parts, briefings, system messages | Translated |
| Title screen, UI graphics, tutorial slides | Translated (original Japanese title logo kept; no official English logo) |
| Opening movie song credits | Translated |
| Staff credits | Translated |

## Required base ISO (unmodified Japanese dump)

- **Base ISO:** {BASE}
- **MD5:** `b1a5b5abbec6041e57cab51c1c53020a`
- **Patched ISO:** {PATCHED}

The patch requires an unmodified Japanese UMD ISO dump matching the hashes above.

## How to apply the patch

Use **xdelta3** (or Delta Patcher / xdelta UI):

```sh
xdelta3 -d -B 1637646336 -s "Shutsugeki Otometachi no Senjou 2.iso" Shutsugeki_Otometachi_no_Senjou_2_EN_v{VERSION}.xdelta otometachi2_en.iso
```

Note the `-B 1637646336` flag when using command-line `xdelta3` (default source window is 64 MB).

## Playing and testing notes

- **Tested in PPSSPP only** (PPSSPPHeadless QA fork qa-4 with hardware-like settings, signed `~PSP` EBOOT, no texture
  packs, no cheats). Real PSP / PS Vita (Adrenaline) hardware has not been tested.
- **Cold boot required:** Boot the patched ISO from a cold boot. Do not load savestates created on the Japanese ISO or an
  older version of the patch (savestates keep old code and text pointers in RAM).
- **Controls:** Circle confirms, Cross cancels, Square opens the system menu / unit command wheel, Triangle inspects
  unit/terrain info, Start skips the opening movie and opens the battle phase menu.

## Known issues and intentional trade-offs

- The Japanese game logo on the title screen, XMB icon, and opening movie stays Japanese (no official English logo exists).
- Terrain matrix stacked column headings and map footer use short terrain names (`Mtn`, `D.River`, `S.Frst`, etc.); the
  in-game tutorial slides provide the full names.
- Narrow table columns use standard military abbreviations (`MBT`, `IFV`, `APC`, `SAM`, `SPAAG`, `MRL`, `ASW`, `AEW`,
  `SP`), `New Colom.` / `New Venez.` in the 94 px battle HUD, and `Night Max` in the 68 px trait pill.
- In Chapter 6 A2 (`SLG/6_A2_SLG:5ecad`), Tsubasa's speaker plate appears where the scene reads as Tsukasa; this matches
  the original Japanese release and voice clip.
- Report any bugs, typos, overflow, or crashes at:
  https://github.com/mtlgames/shutsugeki-otometachi-no-senjou-2-en/issues

## Credits and licence

- Source code and translation tools: MIT Licence
- Fonts used in redrawn graphics: Liberation Sans (SIL OFL 1.1) and Liberation Sans Narrow (Liberation Font License / GPL 2
  with font exception); see `docs/fonts.md` in the repository.
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
- Shutsugeki!! Otometachi no Senjou 2 is (c) SystemSoft Alpha. This is an unofficial fan translation not affiliated with
  SystemSoft Alpha.
