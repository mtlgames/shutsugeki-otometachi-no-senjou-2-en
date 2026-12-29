# Story reviewer brief - Shutsugeki!! Otometachi no Senjou 2 (PSP)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player meets it, judging
what per-batch review (single lines, little context) can't see. Read-only: no edits, no git, no subagents, no commands:
everything you need is in this prompt.

## Input (below)
- The glossary with its rulings, the style reference (voice per character), the synopsis (plot, who is who, late reveals),
  then the chapter: every line in story order, `>> id | speaker | JP` / `EN`. Read all of it before judging, to its last
  line, `## END - N entries`. Side talks and battle lines follow the main scenes and stand on their own.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays
  coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- Children (Annerose, Anneliese, Simon, Elina, Marina, Lilia, Manabi, Beth, and the young mechanics Shoko and Ralf): innuendo about them was made harmless on
  purpose; report any that is left.

- Settled, don't report: the rulings in the glossary; chapter titles (limited to one narrow line, "Ch." stays); the plate
  of SLG/6_A2_SLG:5ecad, which is Tsubasa in the original with Tsubasa's own voice clip (docs/decisions.md D9);
  what the Japanese itself reveals early (INTER/SUBEV:9122c, Misaki's leg) or gets wrong (MAIN/MAIN:1b603b names Europe
  where New York was hit, so the English names neither); lines about children that were reworded harmlessly and no
  longer say what the Japanese does (INTER/SUBEV:11fe82).

## Report: only these lines, nothing before or after
One line per issue, tab-separated, most severe first:
`id<TAB>Critical|Important|Minor<TAB>what is wrong, with the JP gist<TAB>your corrected full English line`
- Critical: continuity break, reveal given away, wrong speaker. Important: voice drift or flattened, emotional beat lost,
  setup or callback dropped, joke dead. Minor: polish.
- The correction is the complete replacement line, ASCII only (plus the symbols already used), one paragraph, no longer
  than about 210 characters.
- Report what is really wrong, not other ways to say it. At most 10 Minor lines.
Last line: `ASSESSMENT<TAB>ok|issue<TAB>N entries read<TAB>one sentence why` (`ok` = no Critical and no Important)
