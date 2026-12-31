"""Release-time verification checks on the built disc (build/kimochi_en.bin + .cue).

    python -X utf8 tools/release_checks.py jp-left      scan built EXE and all reachable DATA00.DAT string slots
    python -X utf8 tools/release_checks.py export-text  write build/text.tsv for boxes.py and run boxes.py
    python -X utf8 tools/release_checks.py debug-off    verify no debug tool, marker text, or warp hooks are in build
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import skill  # noqa: E402
import units  # noqa: E402
import verify  # noqa: E402

sys.path.append(skill.SCRIPTS)
import jp_left  # noqa: E402

BUILT_BIN = ROOT / f"build/{build.NAME}.bin"
KNOWN_EXE = ROOT / "docs/jp_known.txt"
TEXT_TSV = ROOT / "build/text.tsv"
BOXES_TSV = ROOT / "docs/boxes.tsv"


def check_jp_left() -> int:
    """Scan built SLPS_027.12 with jp_left.py and every reachable English string slot in DATA00.DAT."""
    build.unpack()
    errors = []
    checked_slots = 0
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="rel-jpl-") as td:
        tmp = Path(td)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", BUILT_BIN.resolve(), cwd=tmp)
        tree = tmp / "tree"
        exe_file = tree / verify.EXE
        dat_bytes = (tree / verify.DAT).read_bytes()

        # 1. SLPS_027.12 full Shift-JIS scan (no --orig, audited --known list of code/libgte tables)
        r = subprocess.run(
            [sys.executable, "-X", "utf8", "tools/skill.py", "jp_left.py",
             str(exe_file), "--sjis", "--min", "2", "--known", str(KNOWN_EXE)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r.returncode != 0:
            errors.append(f"SLPS_027.12 jp_left.py failed:\n{r.stdout}{r.stderr}")

        # 2. All reachable built string slots in DATA00.DAT (followed from boot script via verify.follow)
        orig_dat, orig_exe = extract.original()
        new_exe = exe_file.read_bytes()
        boot = orig_exe[extract.BOOT:extract.BOOT + extract.word(orig_exe, extract.BOOT)]
        new_boot = new_exe[extract.BOOT:extract.BOOT + extract.word(new_exe, extract.BOOT)]
        blocks = extract.inventory(orig_dat, orig_exe)
        there, bad_follow = verify.follow(blocks, boot, new_boot, dat_bytes)
        errors += bad_follow

        # Map each reached script to its sector offset in built DATA00.DAT
        import cover
        by_sec = cover.follow_sectors(blocks, boot, new_boot, dat_bytes)
        slots = []
        for path, rows, us in units.load():
            if path.stem == "exe":
                continue
            s = int(path.stem[1:])
            if s not in by_sec:
                continue
            sector, block = by_sec[s]
            text, _ = insert.lay_out(us, insert.SIZE)
            for r in rows:
                if r["id"] not in text:
                    continue
                raw = insert.encode(text[r["id"]])
                if len(raw) > r["max"] and not r["ptr"]:
                    continue  # documented unreachable literal left in place (docs/re/extraction.md)
                for at in sorted({extract.word(block, p) for p in r["ptr"]} or {int(r["id"].split("_")[1], 16)}):
                    slots.append((sector * extract.SECTOR + at, r["id"]))
        checked_slots = len(slots)
        reach = jp_left.slot_reach([(off, off) for off, _ in slots], dat_bytes, ends=(b"\0",))
        runs = jp_left.scan_dbcs(dat_bytes, jp_left.sjis_char, reach, 0, len(dat_bytes), 1)
        for s_off, e_off in runs:
            txt = dat_bytes[s_off:e_off].decode("cp932", "replace")
            errors.append(f"DATA00.DAT @ 0x{s_off:08X}: leftover Japanese in reachable string: {txt!r}")

        # 3. EXE default names (4 slots in script/exe.json) must be English ASCII
        for off in (0x11e4, 0x11f0, 0x474bc, 0x474c8):
            seg = new_exe[off:off + 8].split(b"\0", 1)[0]
            if not seg or not seg.isascii():
                errors.append(f"SLPS_027.12 @ 0x{off:x}: non-ASCII default name {seg!r}")

    if errors:
        print("\n".join(errors[:50]), file=sys.stderr)
        print(f"jp-left FAIL: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print(f"jp-left ok: 0 leftover Japanese runs across SLPS_027.12 and {checked_slots} reachable DATA00.DAT slots")
    return 0


def export_text() -> int:
    """Export build/text.tsv (id, group, jp, en) from current English units and verify with boxes.py."""
    rows_out = ["id\tgroup\tjp\ten"]
    def clean(text, group):
        if group == "card":
            return text.replace("\n", " ")
        t = text.replace("[name]", "WWWWWWWW").replace("[family]", "WWWWWWWW")
        t = re.sub(r"\[(?:n|wait|page|clear)\]", r"\\n", t)
        t = units.TOKEN.sub("", t)
        return t.replace("\t", " ").replace("\r", "").replace("\n", r"\n")

    for _, _, us in units.load():
        for u in us:
            g = u["box"]
            jp = clean(u["jp"], g)
            en = insert.CARD.ljust(32, "　") if g == "card" else clean(u["en"] or "", g)
            rows_out.append(f"{u['id']}\t{g}\t{jp}\t{en}")
    TEXT_TSV.parent.mkdir(parents=True, exist_ok=True)
    TEXT_TSV.write_text("\n".join(rows_out) + "\n", encoding="utf-8", newline="\n")
    r = subprocess.run(
        [sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py", str(TEXT_TSV), str(BOXES_TSV)],
        cwd=ROOT,
    )
    return r.returncode


def check_debug_off() -> int:
    """Verify no debug hooks, warp scripts, or marker strings are compiled into build/kimochi_en.bin."""
    build.unpack()
    # 1. Static check: build pipeline must not import or embed tools/debug
    for src in ("tools/build.py", "tools/insert.py", "tools/english.py", "tools/name_entry.py", "tools/movies.py"):
        for line in (ROOT / src).read_text(encoding="utf-8").splitlines():
            code = line.split("#", 1)[0]
            if "warp.lua" in code or "string_viewer.lua" in code or "tools/debug" in code:
                print(f"debug-off FAIL: {src} references tools/debug in code: {code.strip()}", file=sys.stderr)
                return 1
    # 2. Disc check: unpack built disc and verify no Lua files, no marker text, boot script starts at retail Title
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="rel-dbg-") as td:
        tmp = Path(td)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", BUILT_BIN.resolve(), cwd=tmp)
        tree = tmp / "tree"
        for p in tree.rglob("*"):
            if p.suffix.lower() == ".lua":
                print(f"debug-off FAIL: Lua script on disc: {p}", file=sys.stderr)
                return 1
        new_exe = (tree / verify.EXE).read_bytes()
        orig_exe = (build.DISC / "tree" / verify.EXE).read_bytes()
        # Boot script opcodes at BOOT..BOOT+0x90 (before any sector descriptor relocation) must match retail boot flow
        if new_exe[extract.BOOT:extract.BOOT + 0x90] != orig_exe[extract.BOOT:extract.BOOT + 0x90]:
            print("debug-off FAIL: BOOT script prologue differs from retail", file=sys.stderr)
            return 1
        for needle in (b"The quick brown fox", b"VIEW_LIST", b"WARP_DREF"):
            if needle in new_exe:
                print(f"debug-off FAIL: debug/marker artifact in EXE: {needle!r}", file=sys.stderr)
                return 1
    print("debug-off ok: no debug tool, warp hooks, or marker strings in build/kimochi_en.bin")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["jp-left", "export-text", "debug-off"])
    a = ap.parse_args()
    fn = {"jp-left": check_jp_left, "export-text": export_text, "debug-off": check_debug_off}[a.cmd]
    sys.exit(fn())


if __name__ == "__main__":
    main()
