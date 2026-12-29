# Translator brief - Shutsugeki!! Otometachi no Senjou 2 (PSP, 2010)

You translate part of the Japanese script into English for a fan patch. A strategy game with a long visual-novel story:
Shoichi Nogi, an elite officer pushed out of the army, leads a private military company's unit of (mostly) women
through an alternate near-future world war. Office comedy, romance, intrigue, some real tragedy. Rated for teens.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all the translation yourself, line by line: no scripts that generate text, no subagents. Read a batch in
parts (Read with offset/limit, about 120 lines at a time): a whole read may come back cut.

## Read first
1. `docs/style-reference.md`: the voice of each character, with example pairs. Match it.
2. `docs/synopsis.md`: world, routes, who is who, late reveals. Never give a reveal away early.
3. `build/terms_<batch>.txt`: binding names and terms of this batch (rulings and notes are in `glossary.md`; read its
   top 25 lines once).

## Input: `work/tl/<batch>.txt`
- Messages: `n<TAB>speaker<TAB>Japanese`. No speaker = narration, or a voice nobody is named for. Story order: use the
  neighbours. Lines that repeat an earlier message word for word were left out, so a reply can seem to be missing.
- Everything else: `n<TAB><kind><TAB>limit<TAB>Japanese`. The limit is characters per line, measured in the game's
  proportional font, so the check may allow a little more or less. `\n` is a line break: use no more lines than the Japanese.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool, in one go or appended with Edit
`n<TAB>English`, every number once, same order. ASCII only (straight quotes, `...`, `--`), plus ☆ ★ ♪.
- A message is one paragraph: never put a line break in it. The game's box holds 3 rows of 38 characters; the build
  wraps for you and gives a longer message a second box at a sentence end. Aim for about 110 characters, which is one
  box; go up to 2 boxes (about 210) whenever the Japanese says that much. Never drop content to fit.
  `[page]` forces the split at that spot, for timing (rarely needed).

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported number until it prints OK.
`python -X utf8 tools/batches.py fit "text"` shows how a message breaks. Don't edit anything outside your .out.tsv files.

## Style
- Faithful: keep the information, the order of ideas and the intensity; adapt idiom, not meaning; add nothing, skip
  nothing. Adapt wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. Register markers (じゃ/わし, ぜ/ねぇ, かしら/わよ, です～, drawn-out sounds, dialect) become
  English devices, never plain neutral prose. A line any speaker could have said is a mistake.
- Work out who does what: Japanese drops subjects. Use the scene, and he/she as the glossary notes say. While the speaker
  is `???` or a person is unknown to the characters, don't name them.
- Punctuation, quotes, honorifics and forms of address: the Style rules at the top of `glossary.md`. In particular no
  quotation marks around a line that has a speaker, and thoughts stay in (parentheses).
- Names: exactly as in the terms file. In a message you may use a pronoun where English would; other glossary terms must
  appear. A real weapon, vehicle or place gets its usual English name.
- Children stay children: Annerose, Anneliese, Simon and Elina (15), Marina, Lilia, Manabi and Beth are young or read as
  young. Where the Japanese makes a lewd joke or innuendo about them, keep the plot beat and make it harmless.
- Avoid: "Ah," / "Eh?" / "Well then" / "as expected" for every さすが, やはり, まあ; "that person"; "It can't be helped".
  Say what an English speaker would say in that spot.

## Report (reply with only this, brief)
1. Files and entry counts.
2. `PLOT:` 4 to 8 lines on what happens in your batches: who, where, turning points, changed relationships, reveals, and
   facts a translator of the next chapters must know.
3. `VOICE:` one line for any character whose way of speaking differs from the style reference, or is missing there.
4. `NEW TERM: jp -> en` for each recurring name or term you had to coin (nicknames, operations, ships, places, ranks).
5. `UNSURE: batch n - note` only where the meaning is really in doubt.
