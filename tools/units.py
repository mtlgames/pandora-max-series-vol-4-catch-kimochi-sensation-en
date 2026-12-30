"""Display units: the 0x30/0x17 appends that build one page, joined so a translator sees a whole message.

    python -X utf8 tools/units.py build    write tbl/units.tsv (needs the unpacked disc)
    python -X utf8 tools/units.py stats    size of the job, and how the Japanese itself fits the layout rules

script/*.json keeps one row per stored string. Appends whose instructions follow each other directly fill one buffer
before it is shown, so English may flow freely across them: the unit's English lives in its first row's `en`, and
the other rows (status "joined") are emitted empty by the build. An instruction in between (voice, face, choice)
starts a new unit.

tbl/units.tsv: unit id (its first row), box group, lines per page, speaker row, story order, cont, row ids.
`cont` is 1 when the text continues on the page the previous unit left open.
"""
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import english  # noqa: E402

SCRIPT = ROOT / "script"
UNITS = ROOT / "tbl/units.tsv"
BOXES = ROOT / "docs/boxes.tsv"
HUB = 55716  # the scene table: index -> script, in story order from 45; 1-44, 47-49 and 74 are the finale's branches
LATE = {*range(1, 45), 47, 48, 49, 74}

# One display code. ^W takes four characters; two scripts carry short ones, kept as they are.
CODE = r"\^(?:C[0-9a-fA-F]{6}|N[0-9a-fA-F]{2}|T[0-9a-fA-F]{2}|w[0-9a-fA-F]{2}|W(?:[0-9A-Fa-f]{4}|-1|10)|P[CL]\d{3}|[A-Za-z])"
HEAD = re.compile(rf"(?:\^l|\^W(?:[0-9A-Fa-f]{{4}}|-1|10)|\^m)+")
TAIL = re.compile(r"(?:\^[mMLlS]|\^w[0-9a-fA-F]{2}|\^W[0-9A-Fa-f]{4})+$")

# What translators see for the codes: raw -> token. Longest first.
TOKENS = [("^Cff70ff♥^C808080", "♥"), ("^C00ffff；^C808080", "[gloom]"), ("^C00FFFF；^C808080", "[gloom]"),
          ("｜", "[anger]"), ("^C00ffff◇^C808080", "[sweat]"),("^C00ffff▽^C808080", "[tear]"), ("^C808080", "[/]"),
          ("^N00", "[family]"), ("^N01", "[name]"), ("^m", "[n]"), ("^M", "[wait]"), ("^S", "[sync]"),
          ("^B", "[dim]"), ("^b", "[/dim]"), ("^L", "[page]"), ("^l", "[clear]")]
PINK = "^Cff70ff♥^C808080"
SYMBOLS = {"♥": 15, "◇": 13, "；": 13, "▽": 13, "♪": 14, "☆": 15, "○": 15, "□": 15, "△": 15, "×": 14, "■": 15,
           "→": 15}
TOKEN = re.compile(r"\[[^\]\n]*\]")


def to_tokens(raw):
    """Game codes to the bracket tokens of the batches. Reversible: see to_raw."""
    out, i = "", 0
    while i < len(raw):
        for code, token in TOKENS:
            if raw.startswith(code, i):
                out += token
                i += len(code)
                break
        else:
            if m := re.match(CODE, raw[i:]):
                out += f"[{m[0][1:]}]"
                i += len(m[0])
            elif raw[i] == "♥":  # a heart in the colour already set
                out += "[heart]"
                i += 1
            else:
                out += raw[i]
                i += 1
    return out


def to_raw(text):
    back = {token: code for code, token in reversed(TOKENS)} | {"[heart]": "♥"}
    back["[gloom]"], back["[/]"] = "^C00ffff；^C808080", "^C808080"
    text = text.replace("♥", PINK)
    return TOKEN.sub(lambda m: back.get(m[0]) or "^" + m[0][1:-1], text)


def split_codes(raw):
    """(head, body, tail): codes around the text that English keeps without anyone typing them."""
    tail = m[0] if (m := TAIL.search(raw)) else ""
    raw = raw[:len(raw) - len(tail)]
    head = m[0] if (m := HEAD.match(raw)) else ""
    return head, raw[len(head):], tail


def token_width(token):
    if token in ("[name]", "[family]"):
        return 64
    if token in ("[gloom]", "[sweat]", "[tear]", "[heart]", "[anger]"):
        return 15
    return 0


def width(text):
    """Pixels of one line of tokens and characters. The build puts no space between letters (asm/names.asm and
    insert.tighten), one pixel less than the Japanese game's: the English letters bring their outline."""
    total = sum(token_width(t) for t in TOKEN.findall(text))
    for c in TOKEN.sub("", text):
        total += (english.advance(c) if " " <= c <= "~" else SYMBOLS.get(c, 16)) - 1
    return total


def wrap(text, limit, used=0):
    """Lines of at most `limit` pixels, the first one `used` pixels less. [n] is a hard break; [wait] ends its line."""
    out = []
    for para in re.split(r"\[n\]|(?<=\[wait\])", text):
        line = ""
        for word in para.strip().split(" "):
            if (line or used) and width(line + " " + word if line else word) > limit - used:
                out.append(line)
                line, used = word, 0
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
        used = 0
    return out


# ^M waits, then clears a three-line box (seen in scene 64), so a long message may turn pages there.
PAGED = {"dialogue", "event", "room"}


def pages(text, limit, count, x=0, used=0):
    """Wrapped lines of one unit as pages of at most `count`, each a list of lines; [wait] always ends a page.
    The first page has `used` lines and `x` pixels taken."""
    out, page = [], []
    full = count
    for line in wrap(text, limit, x):
        page.append(line)
        if line.endswith("[wait]"):
            out.append(page)
            page = []
    if page:
        out.append(page)
    result = []
    count = full - used
    for page in out:
        while len(page) > count:
            need = -(-len(page) // count)  # turn at a sentence end when that costs no extra page
            cut = next((n for n in range(count, 0, -1) if re.search(r"[.!?…♥)\"\]]$", page[n - 1])
                        and -(-(len(page) - n) // count) < need), count)
            result.append(page[:cut])
            page, count = page[cut:], full
        result.append(page)
        count = full
    return result


def layout(unit, en, limit, start=(0, 0)):
    """The stored text of a unit's English: codes back in, wrapped with ^m, turned with ^M where a page is full.
    start: (pixels, line) where the last unit stopped, if this one goes on in the same page."""
    x, used = start
    glue = english.advance(" ") if x else 0
    turn = ""
    if x and width(wrap(en, limit, x + glue)[0]) == 0:  # not even the first word fits beside the last unit
        x, used, turn = 0, used + 1, "[n]"
    gap = " " if x and glue else ""
    if unit["box"] in PAGED:
        if used >= unit["lines"]:
            x, used, turn, gap = 0, 0, "[wait]", ""
        text = [[line.removesuffix("[wait]") for line in page]
                for page in pages(en, limit, unit["lines"], x + glue if x else 0, used)]
        body = "[wait]".join("[n]".join(page) for page in text)
    else:
        body = "[n]".join(wrap(en, limit, x + glue if x else 0)).replace("[wait][n]", "[wait]")
    return unit["head"] + to_raw(turn + gap + body) + unit["tail"]


def boxes():
    """group -> (pixels, lines)."""
    out = {}
    for line in BOXES.read_text(encoding="utf-8").splitlines()[1:]:
        group, _, px, _, note = line.split("\t")
        out[group] = (int(px), int(note.split()[1]))
    return out


def story_order():
    dat = (ROOT / "work/disc/tree/DATA00.DAT").open("rb")
    dat.seek(HUB * 2048)
    hub = dat.read(16 * 2048)
    word = lambda o: struct.unpack_from("<I", hub, o)[0]  # noqa: E731
    order = {}
    for i in range(1208):
        order.setdefault(word(word(0x1540 + 4 * i) + 4) & 0xffffff, i + 5000 if i in LATE else i)
    return order


def build():
    import extract
    import windows
    dat, _ = extract.original()
    order = story_order()
    size = boxes()
    out = []
    for path in sorted(SCRIPT.glob("*.json")):
        s = 0 if path.stem == "exe" else int(path.stem[1:])
        block = dat[s * 2048:s * 2048 + extract.word(dat, s * 2048)] if s else b""
        layouts = windows.destinations(block) if s else {}
        rows = json.loads(path.read_text(encoding="utf-8"))
        rows.sort(key=lambda r: r["ptr"][0] if r["box"] == "append" else int(r["id"].split("_")[1], 16))
        if 38952 <= s <= 39038:  # quiz: each question, then its four answers (the first is the right one)
            first = 0xb04 if s == 38995 else 0xad4
            rows.sort(key=lambda r: ((r["ptr"][0] - first) // 16, r["ptr"][0]) if r["ptr"] and r["ptr"][0] >= first
                      else ((r["ptr"][0] - 0xa0c) // 4, 0) if r["ptr"] else (-1, 0))
        unit = prev = None
        speaker, open_page = "", False
        for r in rows:
            g = windows.group(s, r, block, layouts)
            if r["jp"].startswith("^l") and r["box"] == "control":
                continue
            if not g:
                continue
            at = r["ptr"][0] if r["ptr"] else 0
            if r["box"] == "append" and prev and g == unit[1] and g != "speaker" and prev["box"] == "append" \
                    and not re.search(r"\^[Ll]$", prev["jp"]) \
                    and at - prev["ptr"][0] - (prev["max"] + 4) // 4 * 4 == 20:
                unit[6].append(r["id"])
            else:
                if g == "speaker":
                    speaker = r["id"]
                lines = size[g][1]
                if r["box"] == "append":
                    target = extract.word(block, at - 4)
                    lines = min([lines, *(max(1, a[3] // 16) for a in layouts[target])])
                told = speaker if g == "dialogue" else ""
                unit = [r["id"], g, lines, told, order.get(s, 9000), int(open_page), [r["id"]]]
                out.append(unit)
            prev = r
            if g != "speaker":
                open_page = r["box"] == "append" and not re.search(r"\^[Ll]$", r["jp"])
                if not open_page:
                    speaker = ""
    UNITS.write_text("unit\tgroup\tlines\tspeaker\torder\tcont\trows\n" + "".join(
        "\t".join([*map(str, u[:6]), " ".join(x.split("_")[1] for x in u[6])]) + "\n" for u in out),
        encoding="utf-8", newline="\n")
    print(f"{len(out)} units, {sum(len(u[6]) for u in out)} rows")


def load():
    """[(path, rows, units)] in file order; a unit is a dict with the batch fields and its stored rows."""
    listed = {}
    for line in UNITS.read_text(encoding="utf-8").splitlines()[1:]:
        uid, group, lines, speaker, order, cont, rows = line.split("\t")
        stem = uid.split("_")[0]
        listed.setdefault(stem, []).append((uid, group, int(lines), speaker, int(order), cont == "1",
                                            [f"{stem}_{x}" for x in rows.split()]))
    out = []
    for path in sorted(SCRIPT.glob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        by_id = {r["id"]: r for r in rows}
        units = []
        for uid, group, lines, speaker, order, cont, ids in listed.get(path.stem, []):
            head, body, tail = split_codes("".join(by_id[i]["jp"] for i in ids))
            units.append(dict(id=uid, box=group, lines=lines, order=order, cont=cont, head=head, tail=tail,
                              speaker_row=by_id[speaker] if speaker else None,
                              speaker=to_tokens(split_codes(by_id[speaker]["jp"])[1]) if speaker else "",
                              jp=to_tokens(body), en=by_id[uid]["en"], rows=[by_id[i] for i in ids]))
        out.append((path, rows, units))
    return out


def stats():
    size = boxes()
    keys, chars, groups, over, long = Counter(), Counter(), Counter(), Counter(), []
    for _, _, units in load():
        page = 0
        for u in units:
            key = (u["box"], u["speaker"], u["jp"], u["lines"])
            keys[key] += 1
            if keys[key] == 1:
                chars[u["box"]] += len(TOKEN.sub("", u["jp"]))
            groups[u["box"]] += 1
            parts = [p.count("[n]") + 1 for p in u["jp"].split("[wait]") if p] or [0]
            parts[0] += page * u["cont"]
            n = max(parts)
            page = 0 if re.search(r"\^[LlM]", u["tail"]) else parts[-1]
            over[(u["box"], min(9, n - u["lines"]))] += n > u["lines"]
            if n > u["lines"] and len(long) < 40:
                long.append((u["id"], u["box"], n, u["lines"]))
            assert to_raw(u["jp"]).lower() == split_codes("".join(r["jp"] for r in u["rows"]))[1].lower(), u["id"]
    print(len(keys), "distinct of", sum(keys.values()), "units;", sum(chars.values()), "characters")
    for g in groups:
        print(g, size[g], groups[g], chars[g], {k[1]: v for k, v in over.items() if k[0] == g and v})
    print(long)


if __name__ == "__main__":
    {"build": build, "stats": stats}[sys.argv[1]]()
