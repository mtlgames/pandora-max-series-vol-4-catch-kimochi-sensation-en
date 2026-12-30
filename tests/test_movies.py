"""The English opening differs from the original only in the picture sectors of the frames that carry text."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mdec  # noqa: E402
import movies  # noqa: E402


def test_only_text_frames_change():
    path = movies.TREE / "CATCHOP.STR"
    if not path.exists():
        pytest.skip("needs the unpacked disc")
    old, new = path.read_bytes(), movies.patches(["CATCHOP"])["CATCHOP.STR"]
    assert len(old) == len(new)
    spots = list(mdec.frames(old))
    drawn = {o // mdec.SECTOR for i in movies.movie_of("CATCHOP").wanted() for o in spots[i][1]}
    changed = {n for n in range(len(old) // mdec.SECTOR)
               if old[n * mdec.SECTOR:(n + 1) * mdec.SECTOR] != new[n * mdec.SECTOR:(n + 1) * mdec.SECTOR]}
    assert changed and changed <= drawn
