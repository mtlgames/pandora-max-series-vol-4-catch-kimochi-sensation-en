"""Custom drawing for gfx/trailer_oni.tsv.

The trailer's big caption is a marquee: each image is one window of a long line scrolling right to left (the sprite
tables of the trailer script, DATA00 sector 58903, give each window's place), with gaps of up to 15 px between windows.
So every image carries whole letters of its own: `big` fits them into the window, all on one baseline. The smaller
captions are cut into images shown side by side; `lines` draws the whole caption in a box that may start left of or
above the image, so each image keeps its share.
"""
from PIL import Image, ImageDraw

import gfx

BIG = 68  # size of the marquee letters
WIDEST = 0.68  # and never wider than this, so that neighbouring windows look alike
EDGE = "#414141"


def _paste(im, mask, at, fill, strokes):
    """Paste the ink mask at `at`, outlines first: strokes is [(width, colour), ..] from the inside out."""
    pad = sum(n for n, _ in strokes)
    wide = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    wide.paste(mask, (pad, pad))
    layers, total = [(wide, fill)], 0
    for n, c in strokes:
        total += int(n)
        layers.insert(0, (gfx.grow(wide, total), c))
    for m, c in layers:
        solid = m.point(lambda v: 255 if v >= 110 else 0)
        im.paste(Image.new("RGBA", m.size, gfx.colour(c)), (at[0] - pad, at[1] - pad), solid)


def big(im, row):
    """One window of the marquee. style: base=Y (baseline in the image), align=l|c|r (the side that joins on)."""
    s, text = row["style"], row["text"]
    f = gfx.font("serif-b", BIG)
    canvas = Image.new("L", (int(f.getlength(text)) + 8, 140), 0)
    ImageDraw.Draw(canvas).text((4, 90), text, font=f, fill=255, anchor="ls", stroke_width=1, stroke_fill=255)
    box = canvas.getbbox()
    ink = canvas.crop((box[0], 0, box[2], canvas.height))
    room = im.width - 4
    width = min(room, round(ink.width * WIDEST))
    ink = ink.resize((width, ink.height), Image.LANCZOS)
    x = 2 + {"l": 0, "c": (room - width) // 2, "r": room - width}[s.get("align", "c")]
    _paste(im, ink, (x, int(s["base"]) - 90), "#ffffff", [(1, EDGE)])


def lines(im, row):
    """Caption lines in the row's box, one size each (sizes=14,12), condensed only when too wide."""
    s = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    sizes = [int(n) for n in s["sizes"].split(",")]
    strokes = [(int(n), c) for k in ("stroke", "stroke2") if k in s for n, c in [s[k].split(",")]]
    pad = sum(n for n, _ in strokes)
    inks = []
    for text, size in zip(row["text"].split("|"), sizes):
        f = gfx.font("serif-b", size)
        box = f.getbbox(text)
        canvas = Image.new("L", (box[2] - box[0] + 24, box[3] - box[1] + 4), 0)
        d = ImageDraw.Draw(canvas)
        if size < 16:
            d.fontmode = "1"  # small letters stay crisp, and run wider than the smooth box
        d.text((8 - box[0], 2 - box[1]), text, font=f, fill=255)
        ink = canvas.crop(canvas.getbbox())
        if ink.width + 2 * pad > w:
            ink = ink.resize((w - 2 * pad, ink.height), Image.LANCZOS)
        inks.append(ink)
    gap = int(s.get("spacing", 2))
    top = y + (h - sum(i.height + 2 * pad for i in inks) - gap * (len(inks) - 1)) // 2
    for ink in inks:
        _paste(im, ink, (x + (w - ink.width) // 2, top + pad), s.get("fill", "#ffffff"), strokes)
        top += ink.height + 2 * pad + gap
