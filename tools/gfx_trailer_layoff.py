"""Custom drawing for gfx/trailer_layoff.tsv: the 'Morning of the Layoff' trailer."""
import numpy as np
from PIL import Image, ImageChops, ImageDraw

import gfx


def stretched(text, w, h, name, fill_w=False):
    """One line as an L mask exactly h high (cap top to descender), condensed to fit w."""
    f = gfx.font(name, 120)
    l, t, r, b = f.getbbox(text)
    _, top, _, bottom = f.getbbox("Hg")
    top, bottom = min(top, t), max(bottom, b)
    mask = Image.new("L", (r - l, bottom - top), 0)
    ImageDraw.Draw(mask).text((-l, -top), text, font=f, fill=255)
    natural = round(mask.width * h / mask.height)
    return mask.resize((max(1, w if fill_w else min(w, natural)), h), Image.LANCZOS)


def paint(im, mask, at, fill, strokes, solid_fill=False):
    """The mask with its outlines, over whatever is there."""
    pad = sum(n for n, _ in strokes)
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (gfx.grow(big, total).point(lambda v: 255 if v >= 110 else 0), c))
    layers.append((big.point(lambda v: 255 if v >= 110 else 0) if solid_fill else big, fill))
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for m, c in layers:
        one = Image.new("RGBA", im.size, (0, 0, 0, 0))
        solid = Image.new("RGBA", big.size, c)
        solid.putalpha(m)
        one.paste(solid, (at[0] - pad, at[1] - pad))
        over = Image.alpha_composite(over, one)
    im.alpha_composite(over)


def strokes_of(style):
    out = []
    for key in ("stroke", "stroke2"):
        if key in style:
            n, c = style[key].split(",")
            out.append((int(n), gfx.colour(c)))
    return out


def head(im, row, solid_fill=False):
    """Tabloid lettering: each line of text fills its share of the box. The box may start outside the
    image (negative x or y), so one caption cut into several pictures joins up again."""
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    lines = row["text"].split("|")
    strokes = strokes_of(style)
    pad = sum(n for n, _ in strokes)
    gap = int(style.get("spacing", 2))
    high = (h - 2 * pad - gap * (len(lines) - 1)) // len(lines)
    align = style.get("align", "c")
    for n, line in enumerate(lines):
        mask = stretched(line, w - 2 * pad, high, style.get("font", "impact"), style.get("wide") == "1")
        left = x + {"l": pad, "c": (w - mask.width) // 2, "r": w - pad - mask.width}[align]
        paint(im, mask, (left, y + pad + n * (high + gap)), gfx.colour(style.get("fill", "#ffffff")), strokes,
              solid_fill=solid_fill)


def tile(im, row):
    """White headline on the black dotted card: rebuild the card (holes every third dot), then letter it."""
    px = im.load()
    x0, y0, x1, y1 = im.getchannel("A").getbbox()
    for y in range(y0, y1):
        for x in range(x0, x1):
            hole = y % 4 == 2 and x % 3 == 0 or y % 4 == 0 and x % 3 == 1
            px[x, y] = (0, 0, 0, 0) if hole else (16, 16, 16, 255)
    head(im, row, solid_fill=True)


def banner(im, row):
    """The title on the tilted ringed banner (two pictures, 128 wide each). The rings are centred on the
    join: take out the letters and put back each ring's own colour, then letter along the tilt."""
    offset = int(row["style"]["at"])
    a = np.array(im)
    solid = a[..., 3] > 0
    lum = a[..., :3].astype(int).sum(axis=2) // 3
    ink = solid & (lum < 90)
    # the letters are white inside a black outline: everything the outline closes off is letter too
    closed = gfx.grow(Image.fromarray((ink * 255).astype("uint8")), 3)
    flood = closed.point(lambda v: 255 if v >= 128 else 0)
    padded = Image.new("L", (im.width + 2, im.height + 2), 0)
    padded.paste(flood, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), 128)
    holes = np.array(padded.crop((1, 1, im.width + 1, im.height + 1))) != 128
    letters = holes & solid
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    good = solid & ~letters

    def rings(cx, cy):
        r = np.rint(np.hypot(xx + offset - cx, yy - cy) * 2).astype(int)
        count = np.bincount(r[good], minlength=r.max() + 1)
        mean = np.bincount(r[good], weights=lum[good], minlength=r.max() + 1) / np.maximum(count, 1)
        return r, count, mean, float(((lum[good] - mean[r[good]]) ** 2).mean())

    best = min(((cx, cy) for cx in range(96, 161, 4) for cy in range(24, 73, 4)), key=lambda c: rings(*c)[3])
    best = min(((best[0] + i, best[1] + j) for i in range(-3, 4) for j in range(-3, 4)), key=lambda c: rings(*c)[3])
    r, count, mean, _ = rings(*best)
    known = np.nonzero(count)[0]
    value = np.interp(r, known, mean[known]).astype("uint8")
    a[letters, :3] = value[letters][:, None]
    clean = Image.fromarray(a)
    im.paste(clean, (0, 0))
    # lettering on a 256-wide strip, tilted like the card, then cut to this half
    text = stretched(row["text"], 206, 34, "impact")
    strip = Image.new("RGBA", (256, 96), (0, 0, 0, 0))
    paint(strip, text, ((256 - text.width) // 2, (96 - text.height) // 2), gfx.colour("#ffffff"),
          strokes_of(row["style"]))
    strip = strip.rotate(float(row["style"]["angle"]), resample=Image.BICUBIC, center=(128, 48))
    part = strip.crop((offset, 0, offset + im.width, im.height))
    part.putalpha(ImageChops.multiply(part.getchannel("A"), Image.fromarray((solid * 255).astype("uint8"))))
    im.alpha_composite(part)


def pat(im, row):
    """The pink 'pon.' drawn over the hand: inpaint it, then letter 'PAT.' in the same pink."""
    import cv2
    a = np.array(im.convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    pink = (r > 165) & (r - g > 55) & (b > g - 10)
    near = np.array(gfx.grow(Image.fromarray((pink * 255).astype("uint8")), 7)) > 0
    rim = near & (r > 50) & (r - g > 25) & (r - b > 15) & (g < 110)
    mask = np.array(gfx.grow(Image.fromarray(((pink | rim) * 255).astype("uint8")), 3))
    # the small loop of the handakuten encloses the letter's own dark rim: take that out too
    _, parts, stats, _ = cv2.connectedComponentsWithStats((mask < 128).astype("uint8"), connectivity=4)
    for n in range(1, len(stats)):
        if stats[n, cv2.CC_STAT_AREA] < 900 and stats[n, cv2.CC_STAT_TOP] < 80:
            mask[parts == n] = 255
    done = cv2.inpaint(np.array(im.convert("RGB")), mask, 5, cv2.INPAINT_NS)
    im.paste(Image.fromarray(done).convert("RGBA"))
    word = stretched(row["text"], 262, 128, "round", True)
    layer = Image.new("L", (word.width + 20, word.height + 20), 0)
    layer.paste(word, (10, 10))
    layer = layer.rotate(7, expand=True, resample=Image.BICUBIC)
    shade = Image.new("RGBA", im.size, (0, 0, 0, 0))
    at = ((320 - layer.width) // 2, (224 - layer.height) // 2)
    paint(shade, layer, at, gfx.colour("#de7b83"), [(4, gfx.colour("#621820"))])
    light = np.array(shade).astype(int)
    ink = (light[..., 0] > 180) & (light[..., 1] > 90)
    ramp = np.clip((150 - np.mgrid[0:224, 0:320][0]) // 4, -6, 20)
    light[..., :3][ink] += ramp[ink][:, None]
    im.alpha_composite(Image.fromarray(np.clip(light, 0, 255).astype("uint8")))


def bang(im, row):
    """The green 'BAAN' effect cut over three sprites: green from light (top) to dark, thick navy rim."""
    mask = stretched(row["text"], im.width - 12, 70, "round", row["style"].get("wide") == "1")
    big = Image.new("L", (96, 96), 0)
    big.paste(mask, ((96 - mask.width) // 2, 13))
    big = big.rotate(8, resample=Image.BICUBIC)
    rim = gfx.grow(big, 5).point(lambda v: 255 if v >= 110 else 0)
    out = Image.new("RGBA", im.size, gfx.colour("#103962"))
    out.putalpha(rim)
    top, bottom = np.array((180, 222, 189)), np.array((49, 148, 74))
    t = np.clip((np.arange(96) - 14) / 68, 0, 1)[:, None]
    grad = (top + (bottom - top) * t).astype("uint8")
    fill = Image.fromarray(np.repeat(grad[:, None, :], 96, axis=1)).convert("RGBA")
    fill.putalpha(big)
    out.alpha_composite(fill)
    im.paste(out, (0, 0))
