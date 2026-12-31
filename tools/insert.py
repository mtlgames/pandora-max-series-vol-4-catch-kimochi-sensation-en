"""English text into the scripts of DATA00.DAT, for the build.

    python -X utf8 tools/insert.py check     lay out and store every line, print what doesn't fit; writes work/insert.txt

A script is a block of 32-bit words addressed by offsets, and every string sits behind pointer words the extraction
listed (`ptr`). English that fits its old place stays there; the rest goes into places freed in the same script, then to
its end. A script that outgrows its sectors moves to the end of DATA00.DAT and every descriptor of it is rewritten.
Text shown with 0x30/0x17 is first copied into a staging buffer in the script: one that is too small for the English
moves to the end too.
"""
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from struct import pack_into

sys.path.insert(0, str(Path(__file__).resolve().parent))
import english  # noqa: E402
import extract  # noqa: E402
import name_entry  # noqa: E402
import units  # noqa: E402
from extract import SECTOR, commands, word  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PART = re.compile(f"({units.CODE})")
CARD = "　　　　　　　　（　　）　Ｃａｔｃｈ！　Ｋｉｍｏｃｈｉ"  # the game writes the slot and date into the first cells


def encode(raw):
    """Stored bytes of game text: ^ codes as they are, ASCII in the new letters, the rest in the game's own table."""
    out = bytearray()
    for i, part in enumerate(PART.split(raw)):
        if i % 2:
            out += part.encode("ascii")
        else:
            for c in part:
                out += english.encode(c) if " " <= c <= "~" else extract.CODEC.encode(c)
    if len(out) % 2:
        raise ValueError(f"odd length: {raw!r}")
    return bytes(out)


def pen(raw, at, px):
    """(x, line) after `raw` is drawn from `at`; the text is wrapped already."""
    x, line = at
    for part in re.split(r"(\^[mMlL])", units.to_tokens(raw).replace("[n]", "^m").replace("[wait]", "^M")
                         .replace("[page]", "^L").replace("[clear]", "^l")):
        if part == "^m":
            x, line = 0, line + 1
        elif part in ("^M", "^l", "^L"):
            x, line = 0, 0
        else:
            x += units.width(part)
    return x, line


def lay_out(us, size):
    """{row id: stored text} for one script's units; units that go on in a page start where the last one stopped."""
    out, notes = {}, []
    at, group, jp_line = (0, 0), None, 0
    for u in us:
        if u["box"] == "card":
            out[u["id"]] = CARD.ljust(32, "　")
            continue
        if u["box"] == "player" or not u["en"]:
            continue
        px, _ = SIZE[u["box"]]
        if u["lines"] == 1:
            px = max(px, dict(speaker=128, rival=64, item=128).get(u["box"], 0))
        start = at if u["cont"] and u["box"] == group else (0, 0)
        if u["head"]:
            start = pen(u["head"], start, px)
        raw = units.layout(u, u["en"], px, start)
        out[u["id"]] = raw
        for r in u["rows"][1:]:
            out[r["id"]] = ""
        if u["box"] != "speaker":
            at, group = pen(raw, at if u["cont"] and u["box"] == group else (0, 0), px), u["box"]
            if u["box"] not in units.PAGED and u["lines"] > 1:
                jp = "".join(r["jp"] for r in u["rows"])
                deep, was = depth(raw, start[1]), depth(jp, jp_line if u["cont"] else 0)
                if u["cont"] and deep > max(was, u["lines"]):
                    notes.append(f"{u['id']} {u['box']}: line {deep}, box has {u['lines']}, Japanese used {was}")
                jp_line = pen(jp, (0, jp_line if u["cont"] else 0), px)[1]
    return out, notes


def depth(raw, line):
    """Most lines on one page of `raw`, which starts on `line`."""
    most = 0
    for page in re.split(r"\^[MlL]", raw):
        most = max(most, line + len(re.findall(r"\^m(?=.)", page, re.S)) + 1)
        line = 0
    return most


SIZE = units.boxes()


class Space:
    """Free places inside a script, and its growing end."""

    def __init__(self, block):
        self.data, self.free, self.known = bytearray(block), [], {}

    def give(self, start, end):
        start, end = -(-start // 4) * 4, end // 4 * 4
        if end - start >= 8:
            self.free.append((start, end))

    def store(self, raw):
        """Offset of these bytes plus their NUL, padded as the compiler does."""
        if raw in self.known:
            return self.known[raw]
        pad = 3 - len(raw) % 4
        full = raw + b"\0" + bytes([pad]) * pad
        fits = [f for f in self.free if f[1] - f[0] >= len(full)]
        if fits:
            a, z = min(fits, key=lambda f: f[1] - f[0])
            self.free.remove((a, z))
            self.data[a:a + len(full)] = full
            if z - a - len(full) >= 8:
                self.free.append((a + len(full), z))
        else:
            a = self.tail(full)
        self.known[raw] = a
        return a

    def tail(self, full):
        while len(self.data) % 4:
            self.data.append(0)
        self.data += full
        return len(self.data) - len(full)


def fills(block, lengths):
    """{buffer offset: most bytes put in it}: appends in script order, from each reset of the index variable."""
    ops = {pc: ("append", block[pc + 2] & 127) for pc in commands(block, b"\x30\x17") if block[pc + 2] & 128}
    for v in {o[1] for o in ops.values()}:
        ops |= {pc: ("set", v) for pc in commands(block, bytes([7, 1, 0, 128 | v]))}
        ops |= {pc: ("add", v) for pc in commands(block, bytes([7, 2, 0, 128 | v]))}
    at, peak = defaultdict(int), defaultdict(int)
    for pc in sorted(ops):
        kind, v = ops[pc]
        if kind == "append":
            dst = word(block, pc + 4)
            at[v] += lengths(word(block, pc + 8))
            peak[dst] = max(peak[dst], at[v])
        elif kind == "set":
            at[v] = word(block, pc + 4) >> 16
        else:
            at[v] += word(block, pc + 4) >> 16
    return peak


def script(s, block, rows, us):
    """(new block, notes) for one script."""
    text, notes = lay_out(us, SIZE)
    new = {}
    by_id = {r["id"]: r for r in rows}
    for i, raw in text.items():
        try:
            new[i] = encode(raw)
        except (ValueError, KeyError) as e:
            notes.append(f"{i}: {e}")
    if not new:
        return block, notes
    room = Space(block)
    where = lambda r: int(r["id"].split("_")[1], 16)  # noqa: E731
    moved = []
    for i, raw in new.items():
        r, at = by_id[i], where(by_id[i])
        if len(raw) <= r["max"]:
            room.data[at:at + r["max"]] = raw.ljust(r["max"], b"\0")
            room.give(at + len(raw) + 1, at + r["max"])
        elif not r["ptr"]:
            notes.append(f"{i} {r['box']}: {len(raw)} bytes, fixed place of {r['max']}")
        else:
            moved.append(i)
            room.give(at, at + r["max"])
    size = {where(r): len(new.get(r["id"], b"\0" * r["max"])) for r in rows}
    peak = fills(block, lambda src: size.get(src, 0))
    for r in rows:
        at = where(r)
        if r["box"] != "buffer" or peak.get(at, 0) + 2 <= r["max"]:
            continue
        need = peak[at] + 2
        fill = block[at:at + 2] if block[at:at + 2] == b"^l" else b""
        start = room.tail((fill + extract.SPACE * (need // 2 + 1))[:need + need % 2] + b"\0\0")
        for p in r["ptr"]:
            pack_into("<I", room.data, p, start)
        room.give(at, at + r["max"])
    for i in sorted(moved, key=lambda i: -len(new[i])):
        start = room.store(new[i])
        for p in by_id[i]["ptr"]:
            if word(block, p) != where(by_id[i]):
                raise ValueError(f"{i}: pointer at {p:#x} changed")
            pack_into("<I", room.data, p, start)
    # Pink nameplate width switch only has entries 0..8 (16 px/cell in JP); set cells from English pixel width so
    # >8-letter names (e.g. "Schoolgirl", "Old Man Sakura") never overflow the jump table and softlock.
    nameplate_len = bytes.fromhex("070300bf00000200070500bf00000200")
    for u in us:
        if u["box"] == "speaker" and u["en"] and u["rows"][0]["box"] == "append":
            at = u["rows"][0]["ptr"][0]
            if bytes(block[at + 4:at + 20]) == nameplate_len:
                cells = min(8, max(4, (units.width(u["en"]) + 15) // 16))
                op = b"\x07\x01\x00\xbf\x00\x00" + cells.to_bytes(2, "little")
                room.data[at + 4:at + 20] = op * 2
    data = room.data
    while len(data) % 4:
        data.append(0)
    pack_into("<I", data, 0, len(data))
    return bytes(data), notes


def tighten(data):
    """The script with no space between letters where its windows ask for 1 to 3 pixels: the letters are wide enough."""
    out = bytearray(data)
    for px in (1, 2, 3):
        for pc in commands(data, bytes([0x30, 0x13, 0, px])):
            out[pc + 3] = 0
    return bytes(out)


def one(job):
    return script(*job)


def descriptors(blocks):
    """{(sector, count): [(owner sector or 0 for the boot script, offset of the location word)]}: every word that
    follows a zero archive number and names a script with the sector count its loads use."""
    out = defaultdict(list)
    for s, b in blocks.items():
        for p in range(8, len(b) - 3, 4):
            loc = word(b, p)
            if loc >> 24 and loc & 0xffffff in blocks and not word(b, p - 4):
                start = loc & 0xffffff
                if (loc >> 24) * SECTOR >= len(blocks[start]):
                    out[start, loc >> 24].append((s, p))
    return out


def insert(dat, exe, want=None):
    """Patch the bytearrays in place; returns (notes, summary). DATA00.DAT grows when scripts move."""
    blocks = extract.inventory(bytes(dat), bytes(exe))
    listed = {path.stem: (rows, us) for path, rows, us in units.load()}
    new, notes = {}, []
    jobs = [(s, block, *listed[f"s{s:05d}"]) for s, block in sorted(blocks.items())
            if f"s{s:05d}" in listed and not (want and s not in want)]
    with ProcessPoolExecutor(6) as pool:
        for (s, *_), (data, said) in zip(jobs, pool.map(one, jobs, chunksize=16)):
            new[s] = tighten(name_entry.patch(data) if s == name_entry.SECTOR else data)
            notes += said
    boot = bytes(exe[extract.BOOT:extract.BOOT + word(exe, extract.BOOT)])
    refs = descriptors({**blocks, 0: boot})
    counts = defaultdict(set)
    for (s, count), where in refs.items():
        counts[s].add(count)
    grown = moved = 0
    todo = []
    for s, data in sorted(new.items()):
        old = -(-len(blocks[s]) // SECTOR)
        need = -(-len(data) // SECTOR)
        grown += max(0, len(data) - len(blocks[s]))
        if need > min(counts[s] or {old}):
            if not counts[s]:
                notes.append(f"s{s:05d}: nothing loads it and its English needs {need} sectors, it has {old}: left as is")
                continue
            if need > 255:
                raise ValueError(f"s{s:05d}: {need} sectors")
            start = len(dat) // SECTOR
            dat += data.ljust(need * SECTOR, b"\xff")
            moved += 1
            todo.append((s, start, need))
            NOW[s] = start
        else:
            dat[s * SECTOR:s * SECTOR + len(data)] = data
            NOW[s] = s
    for s, start, need in todo:
        for count in counts[s]:
            for owner, p in refs[s, count]:
                if owner:
                    pack_into("<I", dat, NOW.get(owner, owner) * SECTOR + p, need << 24 | start)
                else:
                    pack_into("<I", exe, extract.BOOT + p, need << 24 | start)
    sizes = defaultdict(set)
    for s, data in new.items():
        sizes[len(blocks[s])].add(len(data))
    # what tools/debug/warp.lua needs to find the Japanese scripts it names on the English disc
    (ROOT / "work/moved.lua").write_text(
        "return {\n  sizes = {\n" + "".join(f"    [{a}] = {{ {', '.join(map(str, sorted(b)))} }},\n"
                                           for a, b in sorted(sizes.items()))
        + "  },\n  refs = {\n" + "".join(f"    [{count << 24 | s}] = {need << 24 | start},\n"
                                         for s, start, need in todo for count in sorted(counts[s]))
        + "  },\n}\n", encoding="utf-8", newline="\n")
    return notes, f"{len(new)} scripts, {moved} moved to the end, text grew by {grown // 1024} KB"


NOW = {}


def main():
    dat, exe = map(bytearray, extract.original())
    was = len(dat)
    notes, said = insert(dat, exe)
    (ROOT / "work/insert.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(said, f"(DATA00.DAT +{(len(dat) - was) // 1024} KB)")
    print(f"{len(notes)} notes in work/insert.txt")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    sys.exit(main())
