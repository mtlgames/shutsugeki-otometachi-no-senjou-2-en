# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-30 playtest - otometachi2_en.iso sha1 1488b4900303
Evidence: `work/playtest/pt1_inter-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: false alarm on downscaled contact sheet — 3x zoomed crop of `work/playtest/pt1_inter-bugs/0009.sheet1.png` confirms all three dots `(Ugh...` render on screen and `script/INTER/0_00_ARISU.json` already has `(Ugh... This headache's awful...`) step 0009 - wording - Intermission (Alice infirmary event) - Typo: double period `..` instead of three-dot ellipsis `...` after `Ugh` (visible on `0009.sheet1.png`) - "(Ugh.. This headache's awful... Maybe I can get some medicine at the infirmary.)"

## 2026-12-30 playtest - otometachi2_en.iso sha1 1488b4900303
Evidence: `work/playtest/pt3_ch7a2-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in build `0490ba96`, verified in `work/qa/tour/ch_7_A2_00.png` and `view.py read` 33,484/33,484; `12_CH_7_A2` story pass re-reviewed `ok` by codex) step 0001-0003 - text - ADV dialogue (ch_7_A2, Yuu) - page ends mid-sentence with no trailing punctuation, splitting the clause "the conflicts that were inside the NSEU | all along came to the surface" across two 3-line dialogue boxes - "So Ukraine scattered the sparks... or / rather, the conflicts that were inside / the NSEU" -> "all along came to the surface once / Ukraine went independent. That's about / the size of it."
