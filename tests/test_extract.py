"""Extraction checks, including synthetic fixtures usable without the disc."""
import json
import sys
from collections import Counter
from pathlib import Path
from struct import pack_into

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402


def test_custom_glyphs_unknown_byte_and_spaces():
    raw = b"\x81@^N01\x81\x97\x87j\x87kL1R1\xff^m\x81@ "
    assert extract.decode(raw) == "　^N01♥⁉‼{L1}{R1}[FF]^m　 "


def test_adjacent_staging_buffers_and_unknown_append_code():
    b = bytearray(64)
    pack_into("<III", b, 4, 0x871730, 32, 48)
    pack_into("<III", b, 16, 0x871730, 40, 48)
    b[32:48] = b"^l" + extract.SPACE * 7
    b[48:54] = b"^?\xff\xff\x81I"
    sizes, refs = extract.spans(1, bytes(b))
    assert sizes == {32: 8, 40: 8, 48: 6}
    assert refs[48]["append"] == {12, 24}
    assert extract.decode(bytes(b[48:54])) == "^?[FF][FF]！"


def test_table_aliases_and_unreferenced_literal():
    b = bytearray(64)
    pack_into("<II", b, 4, 0xbf010b30, 16)
    pack_into("<III", b, 16, 32, 32, 36)
    b[32:44] = b"\x81c\0\1\x81I\0\1\x81H\0\1"
    b[44:52] = "かな".encode("cp932") + b"\0\3\3\3"
    sizes, refs = extract.spans(1, bytes(b))
    assert refs[32]["table"] == {16, 20}
    assert sizes == {32: 2, 36: 2, 40: 2, 44: 4}
    with pytest.raises(ValueError, match="unclaimed kana"):
        extract.audit(1, bytes(b), {32: 2, 36: 2}, Counter())
    with pytest.raises(ValueError, match="overlapping"):
        extract.audit(1, bytes(b), {44: 4, 46: 2}, Counter())


def test_verify_allows_translation_but_detects_missing_original(tmp_path):
    path = tmp_path / "test.json"
    row = dict(id="s00001_00010", ptr=[8], jp="　…", en="", max=4, box="direct")
    path.write_text(json.dumps([dict(row, en=" ...")]), encoding="utf-8")
    extract.verify(path, [row], "en")
    with pytest.raises(ValueError, match="changed jp"):
        extract.verify(path, [dict(row, jp="…")], "en")
    with pytest.raises(ValueError, match="expected 2"):
        extract.verify(path, [row, row], "en")


@pytest.mark.skipif(not (ROOT / f"rom/{extract.build.ROM}.bin").is_file(), reason="no Japanese dump")
def test_disc_roundtrip_and_coverage():
    extract.run("check")
