"""Custom drawing for gfx/trailer_rubbish.tsv: the Rubbish Blazon trailer.

Most of the pack's captions have no palette of their own, so lettering is given as palette indices (ix=fill,ring,..)
of the image's palette (or pal='s), the same roles the Japanese used.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

HEART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]


def _solid(mask):
    return mask.point(lambda v: 255 if v >= 110 else 0)


def _paste(im, mask, colour):
    im.paste(Image.new("RGBA", mask.size, colour), (0, 0), _solid(mask))


def cap(im, row):
    """One line or name. ix=fill,ring1,.. (palette indices, inside out); bg=N clears the whole image to that index
    first; at=x,y is where this piece sits in the whole caption, whose coordinates the box is in; width= the ring width;
    a trailing heart is drawn as a bitmap."""
    s = row["style"]
    pal = [gfx.rgba(c) for c in gfx.palette(row["img"], s.get("pal"))]
    if "bg" in s:
        im.paste(pal[int(s["bg"])], (0, 0, im.width, im.height))
    if not row["text"]:
        return im
    ix = [int(v) for v in s["ix"].split(",")]
    rings, width = len(ix) - 1, int(s.get("width", 1))
    pad = rings * width
    ox, oy = (int(v) for v in s.get("at", "0,0").split(","))
    bx, by, bw, bh = (int(v) for v in row["box"].split(","))
    raw = row["text"]
    heart = "♥" in raw
    text, after = raw.split("♥", 1) if heart else (raw, "")
    name = s.get("font", "game")
    style = {k: v for k, v in s.items() if k in ("tracking", "xscale")}
    style["aa"] = "0"
    sizes = [15] if name == "game" else range(int(s.get("size", 32)), 8, -1)
    for size in sizes:
        m = gfx.text_mask(text.split("|"), name, size, style)
        box = m.getbbox()
        m2 = gfx.text_mask([after], name, size, style) if after else None
        b2 = m2.getbbox() if m2 else None
        need = box[2] - box[0] + 2 * pad + (9 if heart else 0) + ((b2[2] - b2[0] + 2) if b2 else 0)
        if need <= bw and box[3] - box[1] + 2 * pad <= bh:
            break
    else:
        raise ValueError(f"{row['img']}: {row['text']!r} is {need} px wide, box {bw}")
    m = m.crop((box[0], 0 if name == "game" else box[1], box[2], m.height if name == "game" else box[3]))
    align = s.get("align", "c")
    left = bx + {"l": pad, "c": (bw - need) // 2 + pad, "r": bw - need + pad}[align]
    top = by + (bh - m.height) // 2
    ink = Image.new("L", im.size, 0)
    ink.paste(m, (left - ox, top - oy))
    if heart:
        hx, hy = left - ox + m.width + 2, top - oy + 4
        for j, line in enumerate(HEART):
            for i, c in enumerate(line):
                if c == "1" and 0 <= hx + i < im.width and 0 <= hy + j < im.height:
                    ink.putpixel((hx + i, hy + j), 255)
        if m2 and b2:
            c2 = m2.crop((b2[0], 0 if name == "game" else b2[1], b2[2], m2.height if name == "game" else b2[3]))
            ink.paste(c2, (hx + 9, top - oy))
    for n in range(rings, 0, -1):
        _paste(im, gfx.grow(ink, n * width), pal[ix[n]])
    _paste(im, ink, pal[ix[0]])
    return im


def tilde(im, row):
    """Crisp 1-pixel-thin full-width wave dash (~) matching the JP 16 px sprite slot so punctuation never floats."""
    s = row["style"]
    pal = [gfx.rgba(c) for c in gfx.palette(row["img"], s.get("pal"))]
    ix = [int(v) for v in s["ix"].split(",")]
    bx, by, bw, bh = (int(v) for v in row["box"].split(","))
    ink = Image.new("L", im.size, 0)
    # Smooth 1 px thin sinusoidal wave across bx+2..bx+bw-3 at mid-height (matching JP ～ stroke weight)
    for dx in range(2, bw - 2):
        t = (dx - 2) / max(1, bw - 5)
        dy = round(bh / 2 - 1.5 * np.sin(2 * np.pi * t))
        if 0 <= bx + dx < im.width and 0 <= by + dy < im.height:
            ink.putpixel((bx + dx, by + dy), 255)
    _paste(im, gfx.grow(ink, 1), pal[ix[1]])
    _paste(im, ink, pal[ix[0]])
    return im


# hearts of the wavy caption, per image: they stay, everything else is lettering
HEARTS = {"2519_02": [(28, 0, 60, 32), (116, 36, 142, 61), (27, 78, 60, 103), (236, 84, 248, 98)],
          "2519_07": [(26, 8, 52, 38), (0, 78, 32, 108)]}
# baseline of the wave across the two images (x in the whole 320 px)
WAVE = [(0, 50), (45, 80), (90, 72), (130, 96), (175, 80), (225, 92), (270, 66), (320, 58)]


def wave(im, row):
    """'Heroes get all the girls~!' riding the original's wave over two images; the hearts are kept."""
    img = row["img"]
    a = np.array(im)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0).astype("uint8"), connectivity=8)
    for k in range(1, n):
        x, y, w, h, _ = stats[k]
        if not any(x >= p and y >= q and x + w <= r and y + h <= t for p, q, r, t in HEARTS[img]):
            a[labels == k] = 0
    hearts = Image.fromarray(a, "RGBA")
    ref = "2519_02"
    pal = [gfx.rgba(c) for c in gfx.palette(ref)]
    text = row["text"]
    f = gfx.font("round", 33)
    total = sum(f.getlength(c) for c in text)
    squeeze = min(1.0, 304 / total)
    ink = Image.new("L", (320, 112), 0)
    x = (320 - total * squeeze) / 2
    xs, ys = zip(*WAVE)
    for c in text:
        w = f.getlength(c)
        if c != " ":
            tile = Image.new("L", (64, 64), 0)
            ImageDraw.Draw(tile).text((32, 44), c, font=f, fill=255, anchor="ms")
            mid = x + w * squeeze / 2
            slope = (np.interp(mid + 12, xs, ys) - np.interp(mid - 12, xs, ys)) / 24
            tile = tile.rotate(-np.degrees(np.arctan(slope)) * 0.7, center=(32, 34), resample=Image.BICUBIC)
            if squeeze < 1:
                tile = tile.resize((round(64 * squeeze), 64), Image.LANCZOS)
            ink.paste(255, (round(mid - tile.width / 2), round(np.interp(mid, xs, ys)) - 44), _solid(tile))
        x += w * squeeze
    off = 0 if img == ref else 248
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for grow, i in ((3, 1), (1, 2), (0, 4)):
        m = (gfx.grow(ink, grow) if grow else ink).crop((off, 0, off + im.width, im.height))
        _paste(out, m, pal[i])
    out.alpha_composite(hearts)
    return out


# the logo, 264x104: piece -> where it sits (only the pieces the katakana name crosses)
PLATE = {"2369_10": (0, 40), "2369_14": (120, 40), "2369_09": (200, 40)}


def _letter_plate(a):
    """RGBA array of the whole plate: the katakana name off the wood, 'Rubbish Blazon' on."""
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    wood = (r > 100) & (r > g) & (g > b + 15) & (r - b > 50)
    area = np.zeros(wood.shape, "uint8")
    area[52:79, 28:238] = 1
    ink = cv2.dilate(((area > 0) & ~wood).astype("uint8"), np.ones((3, 3), "uint8")) & area
    ink[51, 40:110] = ~wood[51, 40:110]
    src = a.copy()
    for y in range(50, 80):  # the grain runs across: each row is refilled from its own bare wood
        have = np.flatnonzero((ink[y] == 0) & wood[y] & (src[y, :, 3] > 0))
        need = np.flatnonzero(ink[y])
        if len(need) and len(have):
            a[y, need] = src[y, have[(need * 13 + y * 7) % len(have)]]
    plate = Image.fromarray(a, "RGBA")
    m = gfx.text_mask(["Rubbish Blazon"], "sans-b", 25, {"align": "l"})
    m = m.crop(m.getbbox())
    m = m.transform((m.width + 5, m.height), Image.AFFINE, (1, 0.22, -5, 0, 1, 0), resample=Image.BICUBIC)
    m = m.resize((198, 21), Image.LANCZOS)
    big = Image.new("L", plate.size, 0)
    big.paste(m, (132 - m.width // 2, 55))
    big = _solid(big)
    edge = gfx.grow(big, 3)
    plate.paste(Image.new("RGBA", plate.size, gfx.colour("#101820")), (2, 2), edge)
    _paste(plate, edge, gfx.colour("#182c41"))
    _paste(plate, gfx.grow(big, 1), gfx.colour("#4a7ba4"))
    grad = Image.new("RGBA", plate.size)
    d = ImageDraw.Draw(grad)
    for y in range(plate.height):
        t = min(1.0, max(0.0, (y - 55) / 20))
        c = (246, 255, 255) if t < 0.3 else (197, 230, 246) if t < 0.65 else (148, 205, 238)
        d.line((0, y, plate.width, y), fill=c + (255,))
    plate.paste(grad, (0, 0), big)
    return plate


def logo(im, row):
    """The title plate: the whole 3129_04, or one of the trailer opening's pieces."""
    img = row["img"]
    if img == "3129_04":
        return _letter_plate(np.array(im))
    whole = Image.new("RGBA", (264, 104), (0, 0, 0, 0))
    for k, (x, y) in PLATE.items():
        whole.paste(gfx.picture(k), (x, y))
    whole = _letter_plate(np.array(whole))
    x, y = PLATE[img]
    part = whole.crop((x, y, x + im.width, y + im.height))
    part.putalpha(im.getchannel("A"))
    return part
