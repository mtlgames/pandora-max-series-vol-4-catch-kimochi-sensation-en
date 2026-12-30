"""Unit tests for tools/debug/save.py (PS1 Memory Card save editor and checksums)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save  # noqa: E402


def _synthetic_base() -> bytes:
    """Minimal valid PS1 MC + save block used when work/saves/base.mcd isn't present in a fresh clone."""
    mcd = bytearray(save.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Slot 1 active single-block entry
    d1 = bytearray(save.FRAME_SIZE)
    d1[0] = 0x51
    struct.pack_into("<I", d1, 4, save.BLOCK_SIZE)
    struct.pack_into("<H", d1, 8, 0xFFFF)
    fname = b"BISLPS-02712CATCH_00"
    d1[10 : 10 + len(fname)] = fname
    mcd[save.FRAME_SIZE : save.FRAME_SIZE * 2] = d1
    for i in range(2, 16):
        mcd[i * save.FRAME_SIZE] = 0xA0
    blk = bytearray(b"\xff" * save.BLOCK_SIZE)
    blk[0:4] = b"SC\x13\x01"
    blk[save.OFF_PAYLOAD : save.OFF_PAYLOAD + save.PAYLOAD_BYTES] = b"\x00" * save.PAYLOAD_BYTES
    blk[save.OFF_FAMILY : save.OFF_FAMILY + 9] = save.encode_name8("里見")
    blk[save.OFF_GIVEN : save.OFF_GIVEN + 9] = save.encode_name8("英彦")
    struct.pack_into("<I", blk, save.OFF_CHECKSUM, save.calc_payload_checksum(blk))
    mcd[save.BLOCK_SIZE : save.BLOCK_SIZE * 2] = blk
    save.fix_mc_frame_xors(mcd)
    return bytes(mcd)


def _get_base() -> bytes:
    if save.DEFAULT_BASE.is_file():
        return save.DEFAULT_BASE.read_bytes()
    return _synthetic_base()


def test_base_save_verifies():
    assert save.verify_mcd(_get_base()) == []


def test_edit_recomputes_checksum_and_fields():
    base = _get_base()
    edited = save.edit_save(
        base,
        family="ＷＷＷＷ",
        given="テスト",
        mode=0,
        scene=400,
        sub=2,
        story_active=True,
        bgm=64,
        se=32,
        speed=2,
        unlock_all=True,
        all_items=True,
        gvars={3: 99},
    )
    assert save.verify_mcd(edited) == []
    blk = edited[save.BLOCK_SIZE : save.BLOCK_SIZE * 2]
    assert save.decode_name8(blk[save.OFF_FAMILY : save.OFF_FAMILY + 9]) == "ＷＷＷＷ"
    assert save.decode_name8(blk[save.OFF_GIVEN : save.OFF_GIVEN + 9]) == "テスト　"
    assert struct.unpack_from("<3H", blk, save.OFF_MODE) == (0, 400, 2)
    assert struct.unpack_from("<3H", blk, save.OFF_BGM) == (64, 32, 2)
    assert struct.unpack_from("<h", blk, save.OFF_GVAR + 6)[0] == 99
    assert struct.unpack_from("<I", blk, save.OFF_GMASK + 16 * 4)[0] & 0x80


def test_corrupted_checksum_fails_verify():
    base = bytearray(_get_base())
    base[save.BLOCK_SIZE + save.OFF_SCENE] ^= 0xFF
    errs = save.verify_mcd(base)
    assert any("checksum mismatch" in e for e in errs)
