"""Display units and picture recipes: nothing lost between stored text and batches, drawn pictures keep their size."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402
import units  # noqa: E402

LOADED = units.load()


def test_every_shown_row_is_in_one_unit():
    ids = [r["id"] for _, _, us in LOADED for u in us for r in u["rows"]]
    assert len(ids) == len(set(ids)) == 39191


def test_codes_survive_the_tokens():
    for _, _, us in LOADED:
        for u in us:
            raw = "".join(r["jp"] for r in u["rows"])
            assert (u["head"] + units.to_raw(u["jp"]) + u["tail"]).lower() == raw.lower(), u["id"]


def test_layout_wraps_and_turns_pages():
    unit = dict(box="dialogue", lines=3, head="", tail="^L")
    raw = units.layout(unit, "One two three four five six seven eight nine ten. " * 6 + "[Cffff00]Shizuku[/]♥", 272)
    assert raw.endswith("^Cffff00Shizuku^C808080^Cff70ff♥^C808080^L")
    for page in raw.split("^M"):
        lines = page.split("^m")
        assert len(lines) <= 3
        assert all(units.width(units.to_tokens(x)) <= 272 for x in lines)


@pytest.mark.skipif(not gfx.DAT.is_file(), reason="needs the unpacked disc")
def test_pictures_reencode_to_their_own_bytes():
    for img in ("5509_03", "5509_05", "24396_11", "65135_10"):
        t = gfx.tim(img)
        assert gfx.encode(img, gfx.quantize(img, gfx.picture(img))) == t.raw


@pytest.mark.skipif(not gfx.DAT.is_file(), reason="needs the unpacked disc")
def test_drawn_picture_changes_only_its_box():
    row = dict(img="5509_03", clear="10,3,76,11=at:8,7", text="Options", box="8,2,80,12", group="t", line=1,
               style=dict(font="sans-b", size="11", fill="#de5a8b"))
    _, new, bad = gfx.draw("5509_03", [row])
    old, w = gfx.tim("5509_03").pixels(), gfx.tim("5509_03").w
    assert not bad and new != old
    assert all(8 <= n % w < 88 and 2 <= n // w < 14 for n, (a, b) in enumerate(zip(old, new)) if a != b)
