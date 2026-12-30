"""Build and exercise the diagnostic disc. No changes to Japanese JSON or the normal build."""
import argparse
import json
import re
import string
import subprocess
import sys
from collections import Counter
from pathlib import Path

import english as en
import extract
import windows
from skill import SKILL

import build

ROOT = build.ROOT
QA = Path("work/qa/marker")
CUE = Path("build/marker.cue")
BOXES = Path("docs/boxes.tsv")
PY = [sys.executable, "-X", "utf8"]
CTRL = re.compile(extract.CONTROL.decode("ascii").replace(r"\w", "[a-zA-Z0-9_]"))
ABC = string.digits + string.ascii_uppercase + string.ascii_lowercase
FILL = " The quick brown fox jumps over the lazy dog."


def geometry():
    boxes = {}
    for line in BOXES.read_text("utf8").splitlines()[1:]:
        group, _wrap, limit, _shot, note = line.split("\t")
        xy, lines, _ = note.split(" ",2)
        x,y = map(int, xy.split(","))
        boxes[group] = (x, y, int(limit), int(lines))
    return boxes


def visible(jp):
    # Four full-width saved glyphs at 16 px each, even when the default is shorter.
    return CTRL.sub(lambda m: {"^N00":"W"*8, "^N01":"W"*8,
                    "^m":r"\n", "^M":r"\n", "^l":r"\n", "^L":r"\n"}.get(m[0], ""), jp)


def tag(n):
    if n < len(ABC):
        return ABC[n]
    return ABC[n//len(ABC)-1] + ABC[n%len(ABC)]


def mark(r, label, limit):
    """A local ID, then as much of a test phrase as fits. Keep the VM command stream."""
    jp = r["jp"]
    if r["box"] == "card_title":
        text = jp[:13] + ("ＭＡＲＫ" + chr(0xff21+int(r["id"][-5:],16)//128 % 26)).ljust(19,"　")
        return text.encode("cp932"), text
    if r["box"] == "name":
        name = "Rin" if jp.startswith("里見") else "Jay"
        return en.encode(name) + extract.SPACE * (r["max"]//2 - 3), name
    if jp == "^N01":
        return en.encode(label), label
    raw = bytearray()
    plain = ""
    parts = re.split("(" + CTRL.pattern + ")", jp)
    cells = sum(len(extract.CODEC.encode(t)) for t in parts[::2])//2
    if cells < len(label):
        raise ValueError((r["id"], label, jp))
    token = f"[{label}]" if cells >= len(label)+2 else label
    # Use the room in this literal only. A control is never split between byte pairs.
    remaining = cells - len(token)
    for i, part in enumerate(parts):
        if i % 2:
            raw.extend(part.encode("ascii"))
            plain += visible(part)
        elif part:
            n = len(extract.CODEC.encode(part))//2
            line = token
            token = ""
            for c in FILL[:min(remaining, max(0, n-len(line)))]:
                if en.width(line+c) > limit:
                    break
                line += c
                remaining -= 1
            raw.extend(en.encode(line))
            plain += line
    return bytes(raw), plain


def write_markers():
    dat, exe = extract.original()
    dat, exe = bytearray(dat), bytearray(exe)
    boxes = geometry()
    for sector, count in en.FONTS:
        region = slice(sector*2048, (sector+count)*2048)
        dat[region] = en.font(dat[region], keyboard=sector == en.KEYBOARD)
    out = ["id\tgroup\tjp\ten"]
    index = ["id\tgroup\ttag\thex"]
    counts = Counter()
    for path in sorted(extract.SCRIPT.glob("*.json")):
        s = 0 if path.stem == "exe" else int(path.stem[1:])
        data, start = (dat,s*2048) if s else (exe,0)
        block = data[start:start+extract.word(data,start)] if s else exe
        layouts = windows.destinations(block)
        rows = json.loads(path.read_text("utf8"))
        # Give one-cell fragments first pick of the short codes.
        rows.sort(key=lambda r: len(CTRL.sub("",r["jp"])) if r["jp"] != "^N01" else 999)
        serial = 0
        for r in rows:
            g = windows.group(s, r, block, layouts)
            if not g:
                continue
            off = start + int(r["id"].split("_")[1],16)
            cap = r["max"]
            if extract.CODEC.encode(r["jp"]) != data[off:off+cap]:
                raise ValueError(f"source mismatch: {r['id']}")
            code = tag(serial)
            serial += 1
            raw, plain = mark(r, code, boxes[g][2])
            if len(raw) > cap or len(raw)%2 or b"\0" in raw:
                raise ValueError(f"bad marker length: {r['id']}")
            if g in ("card","player") and len(raw) != cap:
                raise ValueError("short fixed field")
            if g != "card" and any(en.width(line) > boxes[g][2] for line in plain.split(r"\n")):
                raise ValueError(f"marker exceeds pixel budget: {r['id']}")
            data[off:off+cap] = raw.ljust(cap,b"\0")
            counts[g] += 1
            out.append("\t".join([r["id"],g,visible(r["jp"]),plain]))
            index.append("\t".join([r["id"],g,code if g not in ("card","player") else plain,raw.hex()]))
    if counts.keys() != boxes.keys() or counts.total() != 39191:
        raise ValueError(counts)
    QA.mkdir(parents=True,exist_ok=True)
    (QA/"text.tsv").write_text("\n".join(out)+"\n","utf8")
    (QA/"index.tsv").write_text("\n".join(index)+"\n","utf8")
    print(counts.total(), "display records,", len(counts), "groups", flush=True)
    return {"DATA00.DAT": dat, "SLPS_027.12": exe}


def stress(limit, label):
    """Fill the exact advance budget, terminating in a visible right edge."""
    for n in range(len(FILL),-1,-1):
        text = label + FILL[:n]
        remaining = limit - en.width(text)
        for i in range(4):
            if remaining >= 4*i and (remaining-4*i)%8==0:
                return text + "!"*i + "W"*((remaining-4*i)//8)
        if remaining >= 5 and remaining%4:
            for i in range(1,4):
                if remaining >= 5*i and (remaining-5*i)%4==0:
                    return text + ","*i + "!"*((remaining-5*i)//4)
    raise ValueError(limit)


def run(*args):
    subprocess.run([*PY,*args], cwd=ROOT,check=True)


def check_ink(path, x, y, line):
    """Check the rendered bitmap, since a pen advance alone can precede presentation."""
    scripts = str(Path(SKILL) / "scripts")
    if scripts not in sys.path:
        sys.path.append(scripts)
    import sheet
    _, _, _, rows = sheet.rgb(sheet.read_png(str(path)))
    for c in line:
        glyph = en.glyph(c)
        width = glyph[0] >> 4
        for j in range(15):
            for i in range(width):
                byte = glyph[2 + j*((width+3)//4) + i//4]
                if (byte >> (6-2*(i%4))) & 3 == 1:
                    start = (x+i)*3
                    if min(rows[y+j][start:start+3]) < 248:
                        raise ValueError(f"{path.stem}: missing {c!r} at {x+i},{y+j}")
        x += en.advance(c)


def probes():
    lines = ["return {"]
    expected = {}
    ink = []
    samples = {}
    for row in (QA/"index.tsv").read_text("utf8").splitlines()[1:]:
        sid, group, label, raw = row.split("\t")
        samples.setdefault(group, (sid,label))

    def probe(name,x,y,w,count,raw,advance):
        lines.append(f'  {{id="{name}",shot="{name}",hex="{raw.hex()}",rect={{{x},{y},{w},{count*17}}}}},')
        expected[name] = (x+advance,y+(count-1)*17)

    for group,(x,y,w,count) in geometry().items():
        sid,label = samples[group]
        lines.append(f"  -- {sid}")
        if group == "card":
            # Preview the SC title in two 16-cell halves, filling the mutable prefix.
            title = "Ｗ"*13 + label[13:].strip().ljust(19,"Ｗ")
            raw = (title[:16] + "^m" + title[16:]).encode("cp932")
            probe(group,16,64,272,2,raw,128)
            for i in range(2):
                ink.append((group,16,64+17*i,"".join(chr(ord(c)-0xfee0) for c in title[16*i:16*i+16])))
            continue
        line = stress(w, f"[{label}]")
        for row in {0,count-1}:
            ink.append((group,x,y+row*17,line))
        body = [line if i in (0,count-1) else str(i+1) for i in range(count)]
        probe(group,x,y,w,count,b"^m".join(map(en.encode,body)),w)
    for i in range(4):
        line = "".join(map(chr,range(32+i*24,min(127,56+i*24))))+"  W"
        ink.append((f"ascii{i}",18,160,line))
        probe(f"ascii{i}",18,160,272,1,en.encode(line),en.width(line))
    probe("names",18,160,272,1,b"^N00"+en.encode("  ")+b"^N01",en.width("Rin  Jay")+32)
    path = QA/"probe.lua"
    path.write_text("\n".join(lines+["}"]),"utf8")
    dest = QA/"proof"
    run("tools/skill.py","emu.py",CUE,"--out",dest,"--script","tools/debug/string_viewer.lua",
        "--var",f"VIEW_LIST='{path.resolve().as_posix()}'","--frames","3600","--smoke")
    log = (dest/"log.txt").read_text("utf8",errors="replace")
    actual = {name:(int(x),int(y)) for name,x,y in re.findall(r"PEN (\w+) (\d+) (\d+)",log)}
    issues = {g:(p,actual.get(g)) for g,p in expected.items()
              if actual.get(g)!=p or not (dest/f"{g}.png").is_file()}
    if issues:
        raise ValueError(f"pen or shot mismatch (expected, observed): {issues}")
    for group,x,y,line in ink:
        check_ink(dest/f"{group}.png", x, y, line)
    print(f"Verified {len(expected)} cursor positions and {len(ink)} rendered lines")


def tour():
    dest = QA/"tour"
    run("tools/skill.py","scene_states.py","regen","tools/debug/scenes.tsv",
        "--rom",CUE,"--warp","tools/debug/warp.lua","--out",dest,"--jobs","4")
    # Both markers must come from the rebuilt CD, outside the viewer.
    labels = {sid:label for sid,_,label,_ in (line.split("\t") for line in
              (QA/"index.tsv").read_text("utf8").splitlines()[1:])}
    check_ink(dest/"prologue.png",16,138,labels["s40662_00958"])
    check_ink(dest/"prologue.png",18,160,"["+labels["s40662_00974"]+"]")
    run("tools/skill.py","emu.py",CUE,"--out",QA/"entry","--script","tools/debug/warp.lua",
        "--var","SCENE='name_entry'","--route-str",
        "1520 -;8 circle;90 -;8 r2;55 -;8 r2;55 -;8 circle;55 -;8 down;30 -;8 down;30 -;8 circle;65 -;8 select;75 -",
        "--shots","1610,1680,1740,1800,1910,1980","--smoke")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["build","check","probe"])
    command = parser.parse_args().command
    if command != "probe":
        build.pack(write_markers(), (ROOT/CUE).with_suffix(".bin"))
        print("marker sha1",build.sha1(CUE.with_suffix(".bin")),flush=True)
    if command == "check":
        run("tools/skill.py","emu.py",CUE,"--out",QA/"smoke","--frames","2100","--smoke")
    if command != "build":
        probes()
        run("tools/skill.py","boxes.py",QA/"text.tsv",BOXES)
    if command == "check":
        tour()


if __name__ == "__main__":
    main()
