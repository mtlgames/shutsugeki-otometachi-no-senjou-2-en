"""One-command check (pre-commit hook): python -X utf8 tools/check.py

Runs the whole-script validator (tools/batches.py lint) and every tests/test_*.py in its own pytest process, side by
side. tests/test_english.py builds the English and reads it back. Exit 1 when any fails.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    jobs = [["tools/batches.py", "lint"]]
    jobs += [["-m", "pytest", "-q", str(t.relative_to(ROOT))] for t in sorted((ROOT / "tests").glob("test_*.py"))]
    running = [(job, subprocess.Popen([sys.executable, "-X", "utf8", *job], cwd=ROOT, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for job in jobs]
    failed = False
    for job, p in running:
        out = p.communicate()[0].decode("utf-8", "replace").strip()
        failed |= p.returncode != 0
        print(f"== {' '.join(job)}: {'FAILED' if p.returncode else 'ok'}\n{out[-3000:]}")
    sys.exit(int(failed))
