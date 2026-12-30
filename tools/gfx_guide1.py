"""Outlined, textured lettering of the Vol. 1 strategy guide strips.

The fill and outline colours are sampled from each strip's own Japanese letters. A line wider than one TIM is drawn
once on a canvas of `total` pixels and each image takes the slice that starts at `off`.
Style keys: font, size, aa, align (l|c), lead (left margin when align=l), off, total, pal.
"""
from PIL import Image, ImageDraw

import gfx


def _lum(c):
    return (3 * c[0] + 6 * c[1] + c[2]) / 10


def _colours(img, lend):
    """(outline colour, fill colour per row from top to bottom of the original letters)."""
    im = gfx.picture(img, lend)
    px = im.load()
    seen = {}
    rows = []
    for y in range(im.height):
        light = []
        for x in range(im.width):
            c = px[x, y]
            if c[3]:
                seen[c] = seen.get(c, 0) + 1
                if _lum(c) >= 75:
                    light.append(c)
        if len(light) >= 3:
            light.sort(key=_lum)
            rows.append(light[int(len(light) * 0.72)])
    outline = min(sorted(seen, key=seen.get, reverse=True)[:4], key=_lum)
    return outline, rows


def strip(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    font = gfx.font(style.get("font", "sans-cond-b"), int(style.get("size", 12)))
    lines = row["text"].split("|")
    total, off = int(style.get("total", w)), int(style.get("off", 0))
    centred, lead = style.get("align", "l") == "c", int(style.get("lead", 3))
    top, bottom = font.getbbox("Hg")[1], font.getbbox("Hg")[3]
    pitch = bottom - top + 1
    high = bottom - top + pitch * (len(lines) - 1)
    mask = Image.new("L", (total, h), 0)
    draw = ImageDraw.Draw(mask)
    if style.get("aa", "0") == "0":
        draw.fontmode = "1"
    y0 = (h - high) // 2
    for n, line in enumerate(lines):
        box = draw.textbbox((0, 0), line, font=font)
        wide = box[2] - box[0]
        room = total - 2 - (0 if centred else lead - 1)
        narrow = max(1, round(room * float(style.get("squeeze", 1)) ** -1))
        if wide > narrow:
            raise ValueError(f"gfx/{row['group']}.tsv:{row['line']}: {line!r} is {wide} px, {narrow} fit")
        ink_line = Image.new("L", (wide, h), 0)
        pen = ImageDraw.Draw(ink_line)
        pen.fontmode = draw.fontmode
        pen.text((-box[0], y0 + n * pitch - top), line, font=font, fill=255)
        if wide > room:
            ink_line = ink_line.resize((room, h), Image.LANCZOS)
        left = (total - ink_line.width) // 2 if centred else lead
        mask.paste(255, (left, 0), ink_line.point(lambda v: 255 if v >= 110 else 0))

    outline, ramp = _colours(row["img"], style.get("pal"))
    edge = gfx.grow(mask, 1)
    art = Image.new("RGBA", (total, h), (0, 0, 0, 0))
    art.paste(Image.new("RGBA", (total, h), outline), (0, 0), edge)
    px, ink = art.load(), mask.load()
    for j in range(h):
        k = min(len(ramp) - 1, max(0, (j - y0) % pitch * len(ramp) // (bottom - top)))
        for i in range(total):
            if ink[i, j]:
                px[i, j] = ramp[k]
    part = art.crop((off, 0, off + w, h))
    im.paste(part, (x, y), part.getchannel("A"))
    return im
