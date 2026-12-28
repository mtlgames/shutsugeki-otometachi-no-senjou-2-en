# Phase 4 extraction

Run `python -X utf8 tools/extract.py --out work/source` on the SHA-1 checked dump with
`pyeboot==0.3.0`. The default output is `script/`. Any existing JSON there stops a dump.
Only use `--force` to deliberately discard translations. `--lang en` selects the target field.
The extracted source is committed. No working ELF or unpacked disc is needed for the check.

## Rows

- One JSON array per text-bearing file. A script ID like `MAIN/MAIN:5cda5` uses the original
  code-relative hexadecimal string offset and works in `tools/debug/warp.py view`. Other IDs use
  the USRDIR-relative filename and file offset, except EBOOT which uses a virtual address.
  The metadata files use paths relative to PSP_GAME. Numeric fields in JSON are decimal.
- `jp` is verbatim, including spaces, CR and LF. Dialogue groups all the lines of one message.
  `slots` gives each original string start in order. Each LF is followed by a NUL in the file.
  `speaker` and `voice` give context. Nonempty speaker names also have their own IDs.
  For a changed line count the message writer will need to update the u32 preceding the first line.
- `box` identifies the field's role. `max` is an inferred upper bound in bytes excluding NUL,
  or null for variable length or relocatable text. Measure pixel limits separately.
  The default codec is cp932. `tools/extract.py` builds a Thingy table from canonical Python
  mappings with `tools/tbl.py`. Unknown or duplicate bytes use [XX] escapes. No such escapes
  were needed in the original JSON. UTF-8 rows have an explicit codec.
- `ptr` lists EBOOT reference sites. `length_at` is the SFO length field. See [data.md](data.md)
  before touching parser literals, shared references, fixed records or CSV weapon names.
- For translation batches, use the row's own nonempty translation first, then its `ref` ID.
  A reference points directly to the first matching occurrence with the same role, source,
  storage limit, speaker and voice. Short unvoiced dialogue stays independent except for
  acquisition notices. Keep overrides per ID. Never key individual lines by Japanese text.
- `status: data` excludes parser literals, keys, headers, button IDs, snapshot data, font names
  and unreferenced diagnostics from translation. Repeated keys, tokens and headers in one file
  share one row with all original offsets in `slots`. Numeric cells, paths, variable names,
  script labels and pre-existing ASCII-only executable literals are outside the translation list.

## Evidence and limits

`python -X utf8 -m pytest -q tests/test_extract.py` checks 804 files directly from the original
disc. It recreates the source fields and compares IDs, JP, references, limits and context with
the committed JSON. There are 345 banks and 91,839 rows, including 2,141 data rows after the
phase 5 reclassification of the boolean at 28bdfc, and 35,844
independent translation IDs. The walker checks the full instruction stream and rewrites all
strings including paths. See [script.md](script.md) for command and relocation evidence.
Outside the scripts, 55,906 fields round-trip, including 1,021 executable literals with
1,081 direct references and the SFO title.

The independent scan looks for runs of two or more double-byte characters or four halfwidth
bytes on the original bytes, and for UTF-8 in the system-message pool and SFO. It also searches
for NUL-terminated full and short pilot names in subsequent files. It accounts for post-NUL
residue separately. The two long runs of CD in ICNOIRTPS are debug fill. DATA/CHAR, DATA/INTER
and the SLG event tables were checked even though they contributed no rows.

The scan cannot prove that every string is drawn. In particular, the old party and VM state
in ICNOIRTPS and the numbered BUTTON records look internal. Verify this and any parser/display
sharing during the marker tour. Isolated glyphs outside known fields, text constructed by code,
graphics, video and dialogue spoken only in audio need separate checks. The assets are surveyed
in [graphics.md](graphics.md).
