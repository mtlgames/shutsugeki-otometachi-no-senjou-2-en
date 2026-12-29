"""Run the review agent (docs/decisions.md D7) over batches or whole chapters, six at a time. Finished reports are kept.

  python -X utf8 tools/review.py b030 b031 ...       work/review/bNNN.txt (pairs, made here if missing) -> bNNN.report.tsv
  python -X utf8 tools/review.py story [NAME ...]    work/qa/story/chapters/NAME.txt -> work/qa/story/reports/NAME.report.tsv
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import skill

ROOT = Path(__file__).resolve().parents[1]
AGENT = "codex"
COMMON = ("glossary.md", "docs/style-reference.md", "docs/synopsis.md")


def review(brief, source, out):
    parts = [f"# {p}\n\n{(ROOT / p).read_text(encoding='utf-8')}" for p in (brief, *COMMON)]
    parts.append(f"# {source.name}\n\n{source.read_text(encoding='utf-8')}")
    # The report only gets its name once it is whole: a stopped run must not look like a finished review.
    draft = out.with_suffix(".draft")
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.SCRIPTS) / "review_agent.py"), AGENT,
                        "--out", str(draft)], input="\n\n".join(parts).encode("utf-8"), capture_output=True)
    text = draft.read_text(encoding="utf-8").strip() if draft.exists() else ""
    end = re.search(r"^ASSESSMENT\t.*$", text, re.M)
    if r.returncode or not end:
        return f"{source.stem}: FAILED {r.stderr.decode('utf-8', 'replace')[-300:]}"
    out.write_text(text + "\n", encoding="utf-8", newline="\n")
    draft.unlink()
    return f"{source.stem}: {text.count(chr(9) + 'Critical' + chr(9))} critical, " \
           f"{text.count(chr(9) + 'Important' + chr(9))} important | {end[0]}"


def main(args):
    if args[0] == "story":
        folder, out = ROOT / "work/qa/story/chapters", ROOT / "work/qa/story/reports"
        brief = "docs/story-reviewer-brief.md"
        sources = [folder / f"{n}.txt" for n in args[1:]] or sorted(folder.glob("*.txt"))
    else:
        import batches
        out, brief = ROOT / "work/review", "docs/reviewer-brief.md"
        sources = [out / f"{b}.txt" for b in args]
        for s in sources:
            if not s.exists():
                batches.pairs([s.stem], s)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(brief, s, out / f"{s.stem}.report.tsv") for s in sources]
    jobs = [j for j in jobs if not j[2].exists() or j[2].stat().st_mtime < j[1].stat().st_mtime]
    failed = 0
    with ThreadPoolExecutor(6) as pool:
        for line in pool.map(lambda j: review(*j), jobs):
            print(line, flush=True)
            failed |= "FAILED" in line
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
