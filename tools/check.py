"""check.py: the one-command check (the pre-commit hook runs it): every tests/test_*.py, the text lint, the quiz and
the redrawn pictures, side by side."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def main():
    # a temp dir per file in work/: the tests write 578 MB images, and pytest's shared one keeps the last 3 runs
    (ROOT / "work/pytest").mkdir(parents=True, exist_ok=True)
    steps = [[*PY, "-m", "pytest", "-q", "--basetemp", str(ROOT / "work/pytest" / p.stem), str(p)]
             for p in sorted((ROOT / "tests").glob("test_*.py"))]
    if not steps:
        sys.exit("no tests found")
    if (ROOT / f"rom/{build.ROM}.bin").is_file() and build.ISO_TOOLS.is_dir():
        build.unpack()  # once, before the tests start: two of them unpacking into work/disc at the same time would clash
        steps += [[*PY, f"tools/{tool}.py", action] for tool, action in
                  (("batches", "lint"), ("quiz", "check"), ("gfx", "check"))]  # these need the dump's text and art
    runs = [subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for cmd in steps]
    failed = False
    for run in runs:
        out = run.communicate()[0]
        sys.stdout.buffer.write(out + b"\n")
        failed |= run.returncode != 0
    sys.exit(failed)


if __name__ == "__main__":
    main()
