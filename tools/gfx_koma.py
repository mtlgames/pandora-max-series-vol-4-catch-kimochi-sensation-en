"""Lettering on the illustration-gallery postcards (sectors 63478-63663).

Each TIM holds one picture cut into pieces, so recipes give coordinates in the reassembled picture:
80x228 TIM = 160x114 picture (two 80x114 halves); 80x255 TIM = 114x160 picture (80x160 plus a 34 px column in two
pieces).

Style keys (all in picture coordinates):
  area=x,y,x,y,..   polygon to erase (omit: nothing is erased)
  mask=all|dark:N|light:N|red|blue|warm:N|grey:N
                                     which pixels of the area are lettering (warm: spares a blue frame; grey: pencil,
                                     spares coloured and very dark art)
  paper=#rrggbb|inpaint              what replaces them
  grow=N            widen the mask (default 0)
  font, size, fill, stroke=W,#rrggbb, align=l|c|r, pitch=N, rotate=DEG, aa
The row's box is the text box; "|" breaks lines.
"""
from PIL import Image, ImageDraw

import gfx

# (left, top, right, bottom) in the TIM -> (x, y) in the picture
PIECES = {216: [((0, 0, 8, 40), (0, 0)), ((0, 40, 8, 80), (8, 0)), ((0, 80, 8, 120), (16, 0)),
                ((0, 120, 8, 160), (24, 0)), ((0, 160, 8, 196), (32, 8))],
          228: [((0, 0, 80, 114), (0, 0)), ((0, 114, 80, 228), (80, 0))],
          255: [((0, 0, 80, 160), (0, 0)), ((0, 160, 34, 255), (80, 0)), ((34, 160, 68, 225), (80, 95))]}
SIZES = {216: (40, 44), 228: (160, 114), 255: (114, 160)}


def whole(im):
    out = Image.new("RGBA", SIZES[im.height])
    for box, at in PIECES[im.height]:
        out.paste(im.crop(box), at)
    return out


def split(pic, im):
    for box, (x, y) in PIECES[im.height]:
        im.paste(pic.crop((x, y, x + box[2] - box[0], y + box[3] - box[1])), box[:2])


def _wanted(spec, c):
    name, _, n = spec.partition(":")
    lum = (3 * c[0] + 6 * c[1] + c[2]) / 10
    if name == "dark":
        return lum < int(n)
    if name == "light":
        return lum > int(n)
    if name == "red":
        return c[0] - c[1] > int(n or 50)
    if name == "blue":
        return c[2] - c[0] > int(n or 50)
    if name == "grey":  # pencil on white paper, but not the green or black leaves it runs over
        return max(c[:3]) - min(c[:3]) < 32 and int(n or 60) < lum < 245
    if name == "warm":  # red or black lettering and its fringe, but not a blue frame
        return c[0] >= c[2] - 15 and lum < int(n or 245)
    return True


def _erase(pic, style):
    import cv2
    import numpy as np
    nums = [int(v) for v in style["area"].split(",")]
    area = Image.new("L", pic.size, 0)
    ImageDraw.Draw(area).polygon(list(zip(nums[::2], nums[1::2])), fill=255)
    px, inside = pic.load(), area.load()
    mask = Image.new("L", pic.size, 0)
    m = mask.load()
    for y in range(pic.height):
        for x in range(pic.width):
            if inside[x, y] and _wanted(style.get("mask", "all"), px[x, y]):
                m[x, y] = 255
    if n := int(style.get("grow", 0)):
        mask = Image.composite(gfx.grow(mask, n), mask, area)
    if style.get("paper", "inpaint") == "inpaint":
        done = cv2.inpaint(np.array(pic.convert("RGB")), np.array(mask), 3, cv2.INPAINT_TELEA)
        pic.paste(Image.fromarray(done).convert("RGBA"), (0, 0), mask)
    else:
        pic.paste(Image.new("RGBA", pic.size, gfx.colour(style["paper"])), (0, 0), mask)


def _letter(pic, row):
    style = row["style"]
    x, y, w, h = (int(v) for v in row["box"].split(","))
    turn = int(style.get("rotate", 0))
    if turn in (90, -90):
        w, h = h, w
    font = gfx.font(style.get("font", "sans-cond-b"), int(style.get("size", 9)))
    lines = row["text"].split("|")
    edge_w, edge_c = style["stroke"].split(",") if "stroke" in style else (0, "#000000")
    edge_w = int(edge_w)
    top = font.getbbox("H")[1]
    pitch = int(style.get("pitch", font.getbbox("Hg")[3] - top))
    high = pitch * (len(lines) - 1) + font.getbbox("Hg")[3] - top
    layer = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(layer)
    if style.get("aa", "0") == "0":
        draw.fontmode = "1"
    y0 = max(edge_w, (h - high) // 2)
    for n, line in enumerate(lines):
        box = draw.textbbox((0, 0), line, font=font)
        wide = box[2] - box[0]
        if wide + 2 * edge_w > w or high + 2 * edge_w > h + 1:
            raise ValueError(f"gfx/{row['group']}.tsv:{row['line']}: {line!r} is {wide}x{high} in {w}x{h}")
        left = {"l": edge_w, "c": (w - wide) // 2, "r": w - wide - edge_w}[style.get("align", "c")]
        draw.text((left - box[0], y0 + n * pitch - top), line, font=font, fill=255)
    if turn:
        layer = layer.rotate(turn, expand=True)
    if edge_w:
        ring = gfx.grow(layer.point(lambda v: 255 if v >= 110 else 0), edge_w)
        pic.paste(Image.new("RGBA", layer.size, gfx.colour(edge_c)), (x, y), ring)
    pic.paste(Image.new("RGBA", layer.size, gfx.colour(style.get("fill", "#000000"))), (x, y), layer)


def card(im, row):
    pic = whole(im)
    if "area" in row["style"]:
        _erase(pic, row["style"])
    if row["text"]:
        _letter(pic, row)
    split(pic, im)
    return im
