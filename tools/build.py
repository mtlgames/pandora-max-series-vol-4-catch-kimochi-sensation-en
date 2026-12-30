"""build.py: rebuild the disc with the English files -> build/kimochi_en.bin + .cue.

    python -X utf8 tools/build.py              patched build
    python -X utf8 tools/build.py --identity   no patches; must equal the dump byte for byte (exit 1 if not)

The dump is unpacked once to work/disc/ (tree/ + layout.xml) and never edited there: every build works on its own copy,
so a patched tree can't leak into the next build. The copy hardlinks unchanged files: never open one for writing."""
import argparse
import hashlib
import os
import pickle
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = "Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan)"
DISC = ROOT / "work/disc"
ISO_TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
NAME = "kimochi_en"
WITHOUT = set()


def run(*cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    """work/disc/tree + layout.xml from the dump; layout.xml is written last, so a cut-off unpack is redone."""
    if (DISC / "layout.xml").is_file():
        return
    DISC.mkdir(parents=True, exist_ok=True)
    # -x stays relative: it is written into layout.xml, and an absolute path would pack this tree from every copy
    run(ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", ROOT / f"rom/{ROM}.cue", cwd=DISC)


def patched_files():
    """{disc file path, e.g. "DATA00.DAT": new bytes}: fonts, redrawn pictures, text, code, movies."""
    import english
    import extract
    import insert
    import movies
    dat, exe = map(bytearray, extract.original())
    for sector, count in english.FONTS:
        region = slice(sector * 2048, (sector + count) * 2048)
        dat[region] = english.font(dat[region], keyboard=sector == english.KEYBOARD, cells=True)
    for at, raw in pictures():
        dat[at:at + len(raw)] = raw
    notes, said = insert.insert(dat, exe)
    print(said, flush=True)
    (ROOT / "work/insert.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    return {"DATA00.DAT": bytes(dat), "SLPS_027.12": code(bytes(exe)), **movies.patches()}


def code(exe):
    """The executable with every asm/*.asm assembled into it."""
    for source in sorted((ROOT / "asm").glob("*.asm")):
        with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="asm-") as tmp:
            path = Path(tmp) / "SLPS_027.12"
            path.write_bytes(exe)
            r = subprocess.run([str(ROOT / "tools/armips/armips.exe"), str(source), "-root", tmp], capture_output=True,
                               text=True, errors="replace")
            if r.returncode or r.stdout.strip():  # armips says why, and warns, on stdout
                sys.exit(f"{source.name}: {r.stdout}{r.stderr}")
            new = path.read_bytes()
        if len(new) != len(exe) or new == exe:
            sys.exit(f"{source.name}: executable of {len(new)} bytes, was {len(exe)}")
        exe = new
    return exe


def pictures():
    """gfx.patches() of every group, drawn side by side; each is kept in work/ until its files change."""
    import gfx
    with ProcessPoolExecutor(6) as pool:
        return [p for group in pool.map(drawn, [g for g in gfx.groups() if g not in WITHOUT]) for p in group]


def drawn(group):
    import gfx
    own, todo = set(), [f"gfx_{group}"]
    while todo:  # the group's drawing module and the ones it borrows from
        path = ROOT / f"tools/{todo.pop()}.py"
        if path.exists() and path not in own:
            own.add(path)
            todo += re.findall(r"(?m)^(?:from|import) (gfx_\w+)", path.read_text(encoding="utf-8"))
    seen = hashlib.sha1()
    for path in [ROOT / f"gfx/{group}.tsv", *sorted(own), *sorted(ROOT.glob("fonts/*.ttf")), ROOT / "tools/gfx.py",
                 ROOT / "tools/english.py", ROOT / "tbl/tims.tsv"]:
        seen.update(path.name.encode() + path.read_bytes())
    kept = ROOT / f"work/gfx/patches/{group}.pickle"
    if kept.exists():
        key, out = pickle.loads(kept.read_bytes())
        if key == seen.hexdigest():
            return out
    out = gfx.patches([group])
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps((seen.hexdigest(), out)))
    return out


def pack(files, out_bin):
    """Pack the pristine tree with `files` replaced into out_bin + .cue."""
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="pack-") as tmp:
        tmp = Path(tmp)
        shutil.copy(DISC / "layout.xml", tmp)
        for name in files:
            if not (DISC / "tree" / name).is_file():
                sys.exit(f"{name}: not a file on the disc")

        def place(src, dst):  # links, not 550 MB of copies per build
            name = Path(src).relative_to(DISC / "tree").as_posix()
            if name in files:
                Path(dst).write_bytes(files[name])
            elif name == "DATA00.DAT":  # Windows can't delete a link to a file another process has mapped (gfx.py)
                shutil.copyfile(src, dst)
            else:
                os.link(src, dst)
        shutil.copytree(DISC / "tree", tmp / "tree", copy_function=place)
        run(ISO_TOOLS / "mkpsxiso.exe", "-y", "-o", out_bin, "-c", out_bin.with_suffix(".cue"), "layout.xml", cwd=tmp)


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="pack without patches and compare with the dump")
    ap.add_argument("--without", nargs="+", default=[], metavar="GROUP", help="leave these picture groups Japanese")
    a = ap.parse_args()
    WITHOUT.update(a.without)
    check_rom.check()
    unpack()
    out = ROOT / "build" / ("identity.bin" if a.identity else f"{NAME}.bin")
    pack({} if a.identity else patched_files(), out)
    got = sha1(out)
    print(f"{out.relative_to(ROOT).as_posix()}  sha1 {got}")
    if a.identity and got != sha1(ROOT / f"rom/{ROM}.bin"):
        sys.exit("identity build differs from the dump")


if __name__ == "__main__":
    main()
