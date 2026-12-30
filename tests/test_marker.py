"""Regression tests for the marker and translation font."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import english as en
import marker
import windows


def test_ascii():
    chars = "".join(map(chr, range(32,127)))
    assert len(en.ART) == len(chars)
    assert en.encode(chars) == b"".join(bytes([0x84, b]) for b in range(0x9e, 0xfd))
    for c in chars:
        g = en.glyph(c)
        assert len(g) == 2 + 15*((en.advance(c)+2)//4)
        assert any(g[2:]) == (c != " ")
    assert en.width("iii") < en.width("WWW")
    with pytest.raises(ValueError):
        en.encode("é")


def test_ids_and_commands():
    assert len({marker.tag(i) for i in range(1000)}) == 1000
    r = {"box":"append", "jp":"^C00ffee一^N00^m二^L"}
    raw, text = marker.mark(r,"A",272)
    assert raw.startswith(b"^C00ffee" + en.encode("A") + b"^N00^m")
    assert raw.endswith(b"^L")
    assert r"WWWWWWWW\n" in text
    assert marker.mark({"box":"direct","jp":"葵"},"0",80)[0] == en.encode("0")
    assert marker.visible("^W10…^W-1！") == "…！"


def test_window_and_boundaries(monkeypatch):
    monkeypatch.chdir(ROOT)
    data = struct.pack("<IIIIII", 0xa30, 160 << 16 | 18, 48 << 16 | 272,
                       0x03fd0611, 0xb30, 0xce10)
    assert windows.destinations(data)[0xce10] == {(18,160,272,48)}
    for x,y,w,n in marker.geometry().values():
        assert x+w <= 320 and y+17*(n-1)+15 <= 224
        assert en.width(marker.stress(w,"[5]")) == w


def test_all_font_banks():
    path = ROOT / "work/disc/tree/DATA00.DAT"
    if not path.is_file():
        pytest.skip("requires unpacked disc")
    with path.open("rb") as f:
        for sector, n in en.FONTS:
            f.seek(sector*2048)
            old = f.read(n*2048)
            fixed = sector == en.KEYBOARD
            new = en.font(old, keyboard=fixed)
            assert len(new) == len(old)
            assert new[:8] == old[:8] and new[0x746c:0x74ec] == old[0x746c:0x74ec]
            for c in map(chr,range(32,127)):
                a,b = en.encode(c)
                cell = 8 + 4*((a-0x81)*191+b-0x40)
                p = en.POOL + struct.unpack_from("<I",new,cell)[0]
                if fixed and c.isalnum():
                    assert new[p] == 0xff
                else:
                    assert new[p:p+len(en.glyph(c))] == en.glyph(c)
