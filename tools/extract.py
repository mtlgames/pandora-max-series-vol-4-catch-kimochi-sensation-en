"""Extract Catch! script text and check it against the original Japanese disc."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from struct import unpack_from

import build
import check_rom
from tbl import Table

SECTOR = 2048
BOOT = 0x45c70
ROOT = build.ROOT
SCRIPT = ROOT / "script"
SPACE = b"\x81@"
BLANK = re.compile(rb"(?:\^l)?(?:\x81@)+")
RESERVED = re.compile(rb"(?:\^l|\x81@)+")
GLYPH = rb"[\x81-\x84\x87-\x9f\xe0-\xea\xfa\xfb][\x40-\xfc]"
CONTROL = rb"\^(?:[Cs]\w{6}|W(?:\w{4}|10|-1)|P\w{4}|[AFwNT]\w{2}|[BbelLmMOoSV])"
LITERAL = re.compile(rb"(?:" + GLYPH + rb"|" + CONTROL + rb"|L1|R1|\*\*|--)+")
# VM scripts in archive gaps, including duplicates of live scenes. Keep independent IDs.
CUT = (599, *range(38380, 38460, 8), 38484, 38486, 38487, 38488, 38928, 52391,
       54593, 54609, 55732, 55915, 55922, 55929, 55937, 56888, 56889, 57181,
       61799, 62390, 62401)
NAMES = {0x11e4, 0x11f0, 0x474bc, 0x474c8}
FIXED = {
    25712: {0xe30: 16, 0x38e8: 64},
    25726: {0xf38: 16, 0x3be4: 64, 0x3c64: 64},
    54644: {0xf50: 8, 0xf5c: 8, 0x6ae0: 16, 0x6af4: 16},
}
SLOTS = {25712: 0x3898, 25726: 0x3b94}
# SHA-256 of the reviewed address, length, kind and pointer lists, independent of translations.
LAYOUT = "f2cc8928a0bacea261484d0c7226bf3ebc9e48439e506bfb987e1679f20c3cf0"


def original():
    check_rom.check()
    build.unpack()
    files = []
    for name, sha in [("DATA00.DAT", "07e70f900641b116a7337e559a8cc080b813b4e6"),
                      ("SLPS_027.12", "98f126f14ed75cae37094f9855d8eed28c3988e9")]:
        data = (build.DISC / "tree" / name).read_bytes()
        if hashlib.sha1(data).hexdigest() != sha:
            raise ValueError(f"{name}: stale unpack, regenerate work/disc")
        files.append(data)
    return files


def jp_table():
    # Two-byte glyphs take priority over the ASCII used in ^ commands.
    lines = [f"{n:02x}={chr(n)}" for n in range(0x21, 0x7f)]
    lines.append(r"20=\s")
    for lead in (*range(0x81, 0x85), *range(0x88, 0xa0), *range(0xe0, 0xeb)):
        for trail in range(0x40, 0xfd):
            pair = bytes((lead, trail))
            if pair == b"\x81\x97":
                continue
            try:
                char = pair.decode("cp932")
            except UnicodeDecodeError:
                continue
            lines.append(f"{pair.hex()}={char}")
    lines.extend((ROOT / "tbl/jp.tbl").read_text(encoding="utf-8").splitlines())
    return Table(lines)


@lru_cache(maxsize=None)
def decode(raw):
    text, used = CODEC.decode(raw, length=len(raw))
    if used != len(raw) or CODEC.encode(text) != raw:
        raise ValueError(f"roundtrip failed: {text!r}")
    return text


CODEC = jp_table()


def word(data, pos=0):
    return unpack_from("<I", data, pos)[0]


def commands(data, prefix):
    """The compiler interleaves instructions, inline literals and pointer tables."""
    pos = data.find(prefix, 4)
    while pos >= 0:
        if pos % 4 == 0:
            yield pos
        pos = data.find(prefix, pos + 1)


def pointers(data, pos):
    while 4 <= pos <= len(data) - 4:
        target = word(data, pos)
        if not 4 <= target < len(data) or target % 4:
            break
        yield pos, target
        pos += 4


def scripts(dat, exe):
    queue = [exe[BOOT:BOOT + word(exe, BOOT)]]
    found = {}
    for data in queue:
        for pc in commands(data, b"\x09\x01"):
            if pc + 12 > len(data):
                continue
            base = word(data, pc + 8)
            table = pointers(data, base) if data[pc + 2] else [(None, base)]
            for _, ref in table:
                if ref + 8 > len(data) or word(data, ref):
                    break
                loc = word(data, ref + 4)
                sec, count = loc & 0xffffff, loc >> 24
                start = sec * SECTOR
                if not count or start >= len(dat):
                    break
                size = word(dat, start)
                if not 4 < size <= count * SECTOR:
                    break
                if sec not in found:
                    found[sec] = dat[start:start + size]
                    queue.append(found[sec])
    return found


def inventory(dat, exe):
    live = scripts(dat, exe)
    if len(live) != 1842 or live.keys() & set(CUT):
        raise ValueError("script graph changed")
    for s in CUT:
        start = s * SECTOR
        live[s] = dat[start:start + word(dat, start)]
    return live


def audit_archive(dat, exe, blocks):
    sectors = set()
    for s, b in blocks.items():
        last = s + (len(b) + SECTOR - 1) // SECTOR
        sectors.update(range(s, last))
        pad = dat[s * SECTOR + len(b):last * SECTOR]
        if pad.strip(b"\xff"):
            raise ValueError(f"unexpected script tail at sector {s}")
    # Search both complete files, without an alignment restriction. Repeated pixel
    # patterns in VRAM packs also resemble kana but lack compiler padding.
    run = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x76]){4,}")
    for buf in (dat, exe):
        for m in run.finditer(buf):
            if buf is dat and m.start() // SECTOR in sectors:
                continue
            if padded(buf, m.end()) and len(set(m[0])) > 4:
                raise ValueError(f"unexplained kana outside scripts at {m.start():x}")
        for name in ("里見", "英彦"):
            hits = {m.start() for m in re.finditer(name.encode("cp932"), buf)}
            if buf is exe:
                expected = {p for p in NAMES if exe[p:p+4] == name.encode("cp932")}
            else:
                expected = {54644 * SECTOR + i for i in FIXED[54644]
                            if blocks[54644][i:i+4] == name.encode("cp932")}
            if hits != expected:
                raise ValueError(f"unexpected {name} locations: {hits ^ expected}")


def debug_strings(b):
    # 801456d4/e0 advance PC by two words. The next instruction jumps past the label.
    for op in (b"\0\x0b\0\0", b"\0\x0c\0\0"):
        for pc in commands(b, op):
            if pc + 16 < len(b) and word(b, pc + 4) == pc + 16 and word(b, pc + 8) == 4:
                yield pc + 16, word(b, pc + 12)


def references(b):
    """Record the offset of the pointer word itself, including indirect table cells."""
    refs = defaultdict(lambda: defaultdict(set))
    for pc in commands(b, b"0\x17"):
        if b[pc + 2] & 128:
            refs[word(b, pc + 4)]["buffer"].add(pc + 4)
            refs[word(b, pc + 8)]["append"].add(pc + 8)
    for pc in commands(b, b"0\x0b"):
        if pc + 8 > len(b):
            continue
        base = word(b, pc + 4)
        if b[pc + 2:pc + 4] == b"\0\0" and 4 <= base < len(b) and base % 4 == 0:
            # A jump to +0xb30, and a table cell equal to +0xb30,
            # look exactly like the direct opcode. The first can point inside dialogue.
            if word(b, pc - 4) == 4 and b[pc + 4:pc + 8] == b"\0\x0c\0\0":
                continue
            refs[base]["direct"].add(pc + 4)
        elif b[pc + 2] == 1:
            for cell, target in pointers(b, base):
                refs[target]["table"].add(cell)
    for kinds in refs.values():
        if "table" in kinds and "direct" in kinds:
            kinds["direct"] -= kinds["table"]
            if not kinds["direct"]:
                del kinds["direct"]
    return refs


def padded(b, end):
    padding = 3 - end % 4
    return b[end:end + 1 + padding] == b"\0" + bytes([padding]) * padding


def spans(s, b):
    """Return offset -> byte length, without NUL, alignment padding or adjacent data."""
    refs = references(b)
    debug = dict(debug_strings(b))
    spans = FIXED.get(s, {}).copy()
    if s in SLOTS:
        spans.update(dict.fromkeys(range(SLOTS[s], SLOTS[s] + 60, 4), 4))
    if s == 54644:
        for cell in (0xf28, 0xf2c):
            refs[word(b, cell)]["name"].add(cell)
        for cell in (0xa84, 0xa90, 0xaa4):
            refs[word(b, cell)]["keys"].add(cell)
    for i, kinds in refs.items():
        if i in spans:
            continue
        if "buffer" in kinds:
            end = BLANK.match(b, i).end()
            spans[i] = min((j for j in refs if i < j < end and "buffer" in refs[j]), default=end) - i
            continue
        end = b.find(b"\0", i)
        # Append operands are unambiguous. Keep even an unknown code through NUL.
        if end > i and ("append" in kinds or LITERAL.fullmatch(b, i, end) or (s, i) == (38981, 0xfc4)):
            spans[i] = end - i
        elif "append" in kinds:
            raise ValueError(f"{s}+{i:x}: invalid append source")
    # Independently visit compiler literals even if there was no op 30 reference.
    for m in LITERAL.finditer(b):
        i, end = m.span()
        if i % 4 or i in spans or not padded(b, end):
            continue
        # Single kanji-shaped words without pointers occur in DataRefs and binary
        # tables. The last descriptors of these three scripts look like symbols.
        if end - i == 2 and (b[i] >= 0x88 or (s in (56418, 56425, 56432) and i == 0x36dc)):
            continue
        if any(a <= i < z for a, z in debug.items()) or RESERVED.fullmatch(m[0]):
            continue
        if re.fullmatch(rb"chara[0-9]fadein", b[i-12:i]):
            continue
        spans[i] = end - i
    return spans, refs


KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}")
FADE = re.compile(rb"chara[012]fade(?:wait|in|out)\x82\xbe\x82\xe6")
NO_INK = re.compile(r"(?:　|\^(?:C[0-9a-fA-F]{6}|W\w{4}|P\w{4}|w\w{2}|[BblLmMS]))+")


def audit(s, b, lengths, counts):
    """Scan the unmodified bytes, including unaligned kana, outside the pointer walk."""
    covered = bytearray(len(b))
    for i, length in sorted(lengths.items()):
        end = i + length
        if length < 1 or end > len(b) or any(covered[i:end]):
            raise ValueError(f"{s}+{i:x}: overlapping or invalid range")
        covered[i:end] = b"x" * length
    for i, end in debug_strings(b):
        stop = b.index(b"\0", i, end)
        decode(b[i:stop])
        covered[i:stop] = b"d" * (stop - i)
        counts["debug"] += 1
    for m in FADE.finditer(b):
        i, end = m.span()
        if b[i-8:i-4] != b"\x04\0\0\0" or word(b, i-4) <= end:
            raise ValueError(f"{s}+{i:x}: expected jump past diagnostic")
        covered[i:end] = b"d" * (end - i)
        decode(m[0])
        counts["fade"] += 1
    for m in KANA.finditer(b):
        if all(covered[m.start():m.end()]):
            continue
        if (s, m.start(), m[0]) == (58246, 0x1ff0, b"\x82\xbf\x82\xbf"):
            continue  # binary pattern embedded in minigame data
        raise ValueError(f"{s}+{m.start():x}: unclaimed kana {m[0]!r}")


def classify(s, i, jp, refs):
    if s == "exe" or s == 54644 and i in FIXED[s]:
        return "name"
    if i in FIXED.get(s, {}):
        return "card_title" if FIXED[s][i] == 64 else "card_field"
    if s in SLOTS and SLOTS[s] <= i < SLOTS[s] + 60:
        return "slot_number"
    if "buffer" in refs:
        return "buffer"
    if s == 54644 and (0x6b08 <= i < 0x6fdc or i >= 0x748c):
        return "keyboard"
    if NO_INK.fullmatch(jp):
        return "control"
    if not refs:
        return "literal"
    return next(iter(refs))


def records(s, b, lang, counts, layout):
    if s == "exe":
        lengths = dict.fromkeys(NAMES, 8)
        refs = {0x474bc: {"boot": [0x47484]}, 0x474c8: {"boot": [0x47488]}}
    else:
        lengths, refs = spans(s, b)
        audit(s, b, lengths, counts)
    prefix = "exe" if s == "exe" else f"s{s:05d}"
    rows = []
    for i, size in sorted(lengths.items()):
        raw = b[i:i + size]
        jp = decode(raw)
        links = refs.get(i, {})
        kind = classify(s, i, jp, links)
        data = kind in {"control", "buffer", "keyboard", "slot_number"} or not jp.strip()
        row_id = f"{prefix}_{i:05x}"
        ptr = sorted(p for group in links.values() for p in group)
        row = dict(id=row_id, ptr=ptr, jp=jp, **{lang: ""}, max=size, box=kind,
                   status="data" if data else "todo", notes="cut script" if s in CUT else "")
        rows.append(row)
        counts[kind] += 1
        counts["bytes"] += size
        counts["rows"] += 1
        counts["pointers"] += len(ptr)
        layout.update(f"{row_id} {size} {kind} {ptr}\n".encode())
    return rows


def verify(path, expected, lang):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if len(rows) != len(expected):
        raise ValueError(f"{path}: expected {len(expected)} entries, found {len(rows)}")
    for row, source in zip(rows, expected):
        for key in ("id", "jp", "ptr", "max", "box"):
            if row.get(key) != source[key]:
                raise ValueError(f"{path}: {source['id']} changed {key}")
        if not isinstance(row.get(lang), str):
            raise ValueError(f"{source['id']}: missing {lang} field")


def run(action, lang="en", folder=SCRIPT):
    dat, exe = original()
    blocks = inventory(dat, exe)
    audit_archive(dat, exe, blocks)
    counts = Counter()
    layout = hashlib.sha256()
    expected = set()
    if action == "dump":
        folder.mkdir(parents=True, exist_ok=True)
    for s in ["exe", *sorted(blocks)]:
        b = exe if s == "exe" else blocks[s]
        rows = records(s, b, lang, counts, layout)
        if not rows:
            continue
        path = folder / ("exe.json" if s == "exe" else f"s{s:05d}.json")
        expected.add(path)
        if action == "dump" and not path.exists():
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(rows, f, indent=1, ensure_ascii=False)
                f.write("\n")
        verify(path, rows, lang)
    extra = set(folder.glob("*.json")) - expected
    if extra:
        raise ValueError(f"unexpected script file: {min(extra)}")
    if layout.hexdigest() != LAYOUT:
        raise ValueError(f"source range or pointer coverage changed: {layout.hexdigest()}")
    print(f"{len(blocks)} scripts + EXE, {len(expected)} JSON files")
    print(dict(counts))
    print("layout", layout.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("dump", "check"))
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    run(args.action, args.lang)
