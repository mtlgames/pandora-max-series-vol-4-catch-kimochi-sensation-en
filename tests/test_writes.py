"""The build writes only where it means to: fonts, pictures, scripts with their pointers, and the code patches. Every
script the original loads is still loaded, from where the pointers now say."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / f"rom/{build.ROM}.bin").is_file(), reason="no dump here")
SECTOR = extract.SECTOR


def changed(old, new):
    a, b = np.frombuffer(old, np.uint8), np.frombuffer(new[:len(old)], np.uint8)
    return a != b


def test_writes_stay_inside():
    build.unpack()
    dat, exe = extract.original()
    files = build.patched_files()
    new_dat, new_exe = files["DATA00.DAT"], files["SLPS_027.12"]
    blocks = extract.inventory(dat, exe)

    owner = np.zeros(len(dat), np.uint8)  # 1 font, 2 picture, 3 script
    for sector, count in english.FONTS:
        owner[sector * SECTOR:(sector + count) * SECTOR] = 1
    pictures = build.pictures()
    for at, raw in pictures:
        assert not owner[at:at + len(raw)].any(), f"picture at {at:x} overlaps a font or another picture"
        owner[at:at + len(raw)] = 2
    for s, block in blocks.items():
        start = s * SECTOR
        area = slice(start, start + -(-len(block) // SECTOR) * SECTOR)
        assert not (owner[area] == 1).any(), f"script {s} overlaps a font"
        if (owner[area] == 2).any():  # a script that carries its own pictures: they went with it, unharmed
            for at, raw in pictures:
                if start <= at < area.stop:
                    now = insert.NOW.get(s, s) * SECTOR + at - start
                    assert new_dat[now:now + len(raw)] == raw, f"picture at {at:x} was overwritten by text"
        owner[area] = 3
    filler = np.frombuffer(dat, np.uint8) == 0xff  # two scripts grow into the empty last sector of their own load
    stray = np.nonzero(changed(dat, new_dat) & (owner == 0) & ~filler)[0]
    assert not len(stray), f"{len(stray)} bytes changed outside, first at {stray[0]:x}"

    # the executable: the boot script's pointers and whatever the assembler writes, seen on two blank images
    allowed = np.zeros(len(exe), bool)
    allowed[extract.BOOT:extract.BOOT + extract.word(exe, extract.BOOT)] = True
    for blank in (b"\0", b"\xff"):
        allowed |= changed(blank * len(exe), build.code(blank * len(exe)))
    stray = np.nonzero(changed(exe, new_exe) & ~allowed)[0]
    assert not len(stray), f"{len(stray)} bytes changed in the executable, first at {stray[0]:x}"

    # walking the English disc from its boot script finds as many scripts as the original
    assert len(extract.scripts(new_dat, new_exe)) == len(extract.scripts(dat, exe))
