"""Read the built disc back and compare it with the dump, without trusting what the build says it wrote.

    python -X utf8 tools/verify.py [IMAGE.bin]     default build/kimochi_en.bin; exit 0 = all of this holds

- every file but DATA00.DAT, the EXE and the redrawn movies is the original's, byte for byte; the movies keep their size
- from the boot script, following the locations on the English disc reaches every script the original reaches
- every loaded script fits the sectors it is loaded with
- every English line is found where the pointers of the English script lead, ends with a zero, and uses only control codes
  the Japanese uses
What may change in DATA00.DAT and the EXE is tests/test_writes.py's job.
"""
import re
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import movies  # noqa: E402
import units  # noqa: E402
from extract import BOOT, SECTOR, word  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXE, DAT = "SLPS_027.12", "DATA00.DAT"


def follow(blocks, boot, new_boot, new):
    """({original sector: its block on the English disc}, problems), walked from the boot script."""
    refs, bad = {}, []
    for (s, _), places in insert.descriptors({**blocks, 0: boot}).items():
        for owner, p in places if s else []:  # 0 stands for the boot script, which nothing loads
            refs.setdefault(owner, []).append((s, p))
    out, todo = {0: new_boot}, deque([0])
    where = {}
    while todo:
        owner = todo.popleft()
        for s, p in refs.get(owner, []):
            loc = word(out[owner], p)
            at, count = loc & 0xffffff, loc >> 24
            if where.setdefault(s, at) != at:
                bad.append(f"s{s:05d}: loaded from sectors {where[s]} and {at}")
            size = word(new, at * SECTOR)
            if not 4 <= size <= count * SECTOR:
                bad.append(f"s{s:05d}: {size} bytes at sector {at}, but s{owner:05d}+{p:#x} loads {count} sectors")
            elif s not in out:
                out[s] = new[at * SECTOR:at * SECTOR + size]
                todo.append(s)
    return out, bad


def lines(s, now, rows, us, known):
    """(lines read back, problems) of one script."""
    bad, n = [], 0
    text, _ = insert.lay_out(us, insert.SIZE)
    for r in rows:
        if r["id"] not in text:
            continue
        raw = insert.encode(text[r["id"]])
        if len(raw) > r["max"] and not r["ptr"]:
            continue  # a leftover nothing points at stays Japanese: docs/re/extraction.md
        n += 1
        for at in {word(now, p) for p in r["ptr"]} or {int(r["id"].split("_")[1], 16)}:
            got = now[at:at + len(raw) + 1]
            if got != raw + b"\0" and not (got[:-1] == raw and len(raw) == r["max"]):
                bad.append(f"{r['id']}: at {at:#x} {got[:24]!r}, not {raw[:24]!r}")
        if odd := set(re.findall(r"\^(.)", text[r["id"]])) - known:
            bad.append(f"{r['id']}: control codes {sorted(odd)}")
    return n, bad


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    image = Path(argv[0] if argv else ROOT / f"build/{build.NAME}.bin").resolve()
    build.unpack()
    tree, bad = build.DISC / "tree", []
    films = set(movies.patches())
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="verify-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", image, cwd=tmp)
        files, got = ({p.relative_to(t).as_posix() for p in t.rglob("*") if p.is_file()} for t in (tree, tmp / "tree"))
        if files != got:
            bad.append(f"files differ: {sorted(files ^ got)}")
        for name in sorted(files & got):
            a, b = tree / name, tmp / "tree" / name
            if name in films:
                if a.stat().st_size != b.stat().st_size:
                    bad.append(f"{name}: {a.stat().st_size} bytes, now {b.stat().st_size}")
            elif name not in (EXE, DAT) and build.sha1(a) != build.sha1(b):
                bad.append(f"{name} changed")
        new, new_exe = (tmp / "tree" / DAT).read_bytes(), (tmp / "tree" / EXE).read_bytes()
    print(f"{len(files) - 2 - len(films)} files as on the dump, {len(films)} redrawn movies")

    dat, exe = extract.original()
    if len(new_exe) != len(exe):
        bad.append(f"{EXE}: {len(exe)} bytes, now {len(new_exe)}")
    boot, new_boot = (e[BOOT:BOOT + word(e, BOOT)] for e in (exe, new_exe))
    blocks = extract.inventory(dat, exe)
    there, said = follow(blocks, boot, new_boot, new)
    bad += said
    loaded = extract.scripts(dat, exe)
    if lost := [s for s in loaded if s not in there]:
        bad.append(f"{len(lost)} scripts not reached any more: {lost[:8]}")

    listed = {path.stem: (rows, us) for path, rows, us in units.load()}
    known = {c for rows, _ in listed.values() for r in rows for c in re.findall(r"\^(.)", r["jp"])}
    total = 0
    for s, now in sorted(there.items()):
        if f"s{s:05d}" in listed:
            n, said = lines(s, now, *listed[f"s{s:05d}"], known)
            total += n
            bad += said
    print(f"{len(there) - 1} scripts reached, {len(loaded)} of them known loads; {total} English lines read back")
    for line in bad[:60]:
        print("BAD", line)
    print(f"{len(bad)} problems")
    return bool(bad) or not total


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
