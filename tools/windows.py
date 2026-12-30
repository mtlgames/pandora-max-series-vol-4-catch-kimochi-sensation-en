"""Associate each extracted pointer with its display, independently of storage."""
import re
from collections import defaultdict
from struct import unpack_from

from extract import word

# VM scratch space. 31/17 and 31/18 supply the name/time before display.
SCRATCH = {"s25712_00e30", "s25726_00f38", "s05271_06490", "s05271_064b0",
           "s39577_06da0", "s39577_06dc0"}


def destinations(data):
    """Follow 30/0a (open) to 30/0b (display) to classify 30/17 appends."""
    result = defaultdict(set)
    for m in re.finditer(rb"\x30\x0a..(.{8})\x11\x06\xfd\x03", data, re.DOTALL):
        if m.start() % 4:
            continue
        for p in range(m.end(), min(m.start()+120, len(data)-7), 4):
            if data[p:p+2] == b"\x30\x0a":
                break
            if data[p:p+3] == b"\x30\x0b\0":
                result[word(data,p+4)].add(unpack_from("<4H", m[1]))
                break
    return result


def group(s, r, data, windows):
    kind, jp = r["box"], r["jp"]
    off = int(r["id"].split("_")[1], 16)
    if kind in ("buffer", "slot_number", "keyboard", "control") or r["id"] in SCRATCH:
        return None
    if kind == "name":
        return "player"
    if kind == "card_title":
        return "card"
    if kind == "append":
        targets = {word(data, p-4) for p in r["ptr"]}
        shapes = {a[:2] for t in targets for a in windows[t]}
        if len(shapes) != 1:
            raise ValueError((r["id"], shapes))
        return {(18,160): "dialogue", (16,138): "speaker", (24,16): "narration",
                (30,162): "event", (8,16): "overlay", (46,16): "inset",
                (86,16): "aside", (36,48): "explanation"}[shapes.pop()]
    if s == 187:
        return "choice"
    if s == 5204:
        return "letter" if jp.count("^m") > 3 else "wide_letter"
    if 5163 <= s <= 5217:
        return "guide"
    if s in (5271, 39577):
        if off < 0x6400:
            return "convert"
        if off in (0x6d48, 0x6d54, 0x6d60):
            return "count"
        return "game" if off >= 0x6f50 or off == 0x6424 else "prize"
    if s == 24996:
        return "item"
    if s in (25712, 25726):
        return "slot" if kind == "table" else "message"
    if s == 25927:
        return "backdrop" if off < 0x263c8 else "photo_no" if jp.isdigit() else "photo_help"
    if 28216 <= s <= 28448:
        if off < 0x1000:
            return "room_menu"
        return "room_name" if len(r["ptr"]) > 2 else "room"
    if s in (30912,30936):
        return "caption"
    if s == 38374:
        return "gallery"
    if s in (38890, 58333):
        if s == 58333 and off < 0x19000:
            return "rival" if off != 0x16850 else "contestant"
        if s == 38890 and off < 0x803c:
            return "result"
        if off in (0x8718,0x1a1f4):
            return "footer"
        if off >= (0x8738 if s == 38890 else 0x1a228):
            return "page"
        return "rules"
    if 38952 <= s <= 39038:
        # 38995 repeats a run of questions before its answer array.
        return "question" if r["ptr"][0] < (0xb04 if s == 38995 else 0xad4) else "answer"
    if s == 39158:
        return "genre" if "^m" in jp else "level" if kind == "table" else "debug"
    if s == 39217 or s == 62390:
        return "debug"
    if s in (39644,39684,43320,54593,54609):
        if jp.startswith("^WFFFF"):
            return "speaker"
        return "table_text"
    if s == 54644:
        return "help" if kind == "direct" else "tab"
    if s in (57181,58652):
        return "checkpoint"
    if r["id"] == "s54665_047bc":
        return "small_bubble"
    if s in (38928,59770,61799,62401) or 54665 <= s <= 55685:
        return "bubble"
    raise ValueError(r["id"])
