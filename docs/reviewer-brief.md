# Translation reviewer brief - Shutsugeki!! Otometachi no Senjou 2 (PSP)

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents, no commands: everything
you need is in this prompt. The check tool already enforced ids, control codes, encoding, width, glossary spellings and
stub lines: judge translation quality.

## Input (below)
- The glossary with its rulings, the style reference (voice per character), the synopsis, then the pairs file: every
  translated entry as `>> id | speaker | JP` / `EN`, with context lines around them that have no `>>`. Read all of it, to
  its last line, `## END - N entries`.
- A dialogue box holds 3 rows of 38 characters; a message may take two boxes. Table and menu entries have hard width limits,
  so agreed short forms are fine there. Lines that repeat an earlier message word for word share its translation.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, wrong subject.
- Consistency: glossary names exactly; forms of address and honorifics per the rulings.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly in English.
- Voice, against each speaker's row in the style reference: quirks, register and emotional intensity must come through, not
  be normalised into neutral prose.
- Naturalness: calques, stiff or unidiomatic English, a sentence that is hard to follow.
- Children (Annerose, Anneliese, Simon, Elina, Marina, Lilia, Manabi, Beth) stay children: innuendo about them was made
  harmless on purpose; report any that is left.

## Report: only these lines, nothing before or after
One line per issue, tab-separated, most severe first:
`id<TAB>Critical|Important|Minor<TAB>what is wrong, with the JP gist<TAB>your corrected full English line`
- Critical: meaning reversed, wrong speaker, nonsense. Important: clear mistranslation or omission, glossary inconsistency,
  a voice flattened, an emotional beat or joke lost. Minor: style.
- The correction is the complete replacement line, ASCII only (plus the symbols already used), one paragraph, no longer
  than about 210 characters for a message, or no longer than the current English for a table entry.
- Report what is really wrong, not other ways to say it. At most 10 Minor lines.
Last line: `ASSESSMENT<TAB>Approved|Needs fixes<TAB>N entries read<TAB>one sentence why`
