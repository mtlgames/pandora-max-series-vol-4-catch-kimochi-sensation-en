import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


def test_one_ellipsis_per_pause():
    entry = {"id": "x", "jp": "………………", "box": "dialogue", "max": 40, "lines": 3}
    said = [any("for a pause" in p for p in batches.problems(entry, en, [])) for en in ("...", "...!?", "......", "Oh....")]
    assert said == [False, False, True, True]
