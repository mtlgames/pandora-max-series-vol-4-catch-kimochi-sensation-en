"""This game's side of tools/batches.py (its ADAPTER names): entries are display units from tools/units.py."""
import json
import re

import units

TOKEN = units.TOKEN
FREE = {"[n]", "[wait]", "[name]", "[family]"}
VARIABLE = r"\[T[0-9A-Fa-f]{2}\]"
NEWLINE = "[n]"
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "さま": "-sama", "様": "-sama",
              "先生": "-sensei", "センセイ": "-sensei", "センパイ": "-senpai", "先輩": "-senpai"}
LISTS = set()
# the Japanese puts the hero's name over someone else's line here: named in English (`batches.py fix FILE --only`)
WRONG_SPEAKER = {"s57598_01db0", "s57598_01f04", "s58026_00eb0", "s58139_08bcc"}
SIZE = units.boxes()
NARRATIVE = {"narration", "overlay", "bubble", "table_text"}  # 3+ lines a page, turned only by the script's own codes


def docs():
    """(path, {rows, units}, units) per script file. `rep` is the first unit in story order with the same text."""
    first, loaded = {}, units.load()
    for _, _, us in sorted(loaded, key=lambda x: (x[2][0]["order"] if x[2] else 0, x[0])):
        for u in us:
            u["jp"] = u["jp"].strip("　 ")
            u["same"] = (u["box"], u["speaker"], u["jp"], u["lines"])
            u["rep"] = first.setdefault(u["same"], u["id"])
    for path, rows, us in loaded:
        yield path, dict(rows=rows, units=us), us


def write_doc(path, doc):
    for u in doc["units"]:
        u["rows"][0]["en"] = u["en"]
        for r in u["rows"]:
            r["status"] = "todo" if not u["en"] else "done" if r is u["rows"][0] else "joined"
    path.write_text(json.dumps(doc["rows"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def expand(new):
    """English for a unit also goes to every other unit with the same text, speaker and box."""
    all_units = [u for _, _, us in docs() for u in us]
    by_text = {u["same"]: new[u["id"]] for u in all_units if u["id"] in new}
    return {u["id"]: new.get(u["id"], by_text.get(u["same"])) for u in all_units if u["same"] in by_text}


def limit_label(entry):
    px, _ = SIZE[entry["box"]]
    return f"{px * 10 // 62}x{room(entry)}"  # an average letter is 6.2 pixels with its gap


def room(entry):
    """Lines per page: the box's, or the Japanese's own count where the box shows more (scrolled lists)."""
    return max(entry["lines"], *(p.count("[n]") + 1 for p in re.split(r"\[wait\]|\[sync\]", entry["jp"])))


def lines(en):
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width(line, entry):
    return units.width(line)


def width_problems(entry, en):
    if en and entry["jp"].strip() in ("^N00", "^N01", "[name]", "[family]") and entry["id"] not in WRONG_SPEAKER:
        # one fix would rename him everywhere
        return ["the game puts the hero's name here itself: leave it empty"]
    px, _ = SIZE[entry["box"]]
    if entry["lines"] == 1:  # the game's own longest names pass the measured plate: 8 characters
        px = max(px, units.width(entry["jp"]), dict(speaker=128, rival=64, item=128).get(entry["box"], 0))
    if entry["box"] == "card":  # a memory card title: cells, not pixels
        return [f"over {32} cells"] if len(en) > 32 else []
    wrapped = units.wrap(en, px)
    out = [f"over {px} pixels: {line!r}" for line in wrapped if units.width(line) > px]
    if entry["box"] in ("inset", "aside", "choice") and len(wrapped) != entry["jp"].count("[n]") + 1:
        out.append(f"{len(wrapped)} lines, the menu cursor counts on {entry['jp'].count('[n]') + 1}: " + " / ".join(wrapped))
    if entry["box"] in units.PAGED:
        return out  # layout() turns the page
    count, most = 0, 0
    for line in wrapped:
        count += 1
        most = max(most, count)
        if "[wait]" in line or "[sync]" in line and entry["box"] == "bubble":
            count = 0
    if entry["box"] == "narration" and entry["jp"].count("[n]") + entry["jp"].count("[wait]") < 11:
        most = len(wrapped)
    if most > room(entry):
        out.append(f"{most} lines of {px} pixels, box has {room(entry)}: " + " / ".join(TOKEN.sub("", x) for x in wrapped))
    return out


def story(synopsis):
    """Chapters by scene-table index: `scenes: 45-90 5001-5049` (tbl/units.tsv `order`) or `scripts: s54665 ..`
    under a `## heading` of the synopsis."""
    out, heading, loaded = [], None, units.load()
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and (m := re.match(r"(scenes|scripts): (.+)", line)):
            entries = []
            for part in m[2].split():
                a, _, b = part.partition("-")
                if m[1] == "scenes":
                    hit = [x for x in loaded if x[2] and int(a) <= x[2][0]["order"] <= int(b or a)]
                    hit.sort(key=lambda x: x[2][0]["order"])
                else:
                    hit = [x for x in loaded if x[2] and a <= x[0].stem <= (b or a)]
                entries += [u for x in hit for u in x[2]]
            out.append((heading, entries))
    return out


def encodable(char):
    return " " <= char <= "~" or char in units.SYMBOLS
