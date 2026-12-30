"""Custom drawing for gfx/trailer_rubbish2.tsv (the 'Rubbish Blazon 2' promo trailer)."""
import numpy as np
from PIL import Image

import gfx


def _mask(lines, box, style):
    """The text as a slanted (slant= pixels right per pixel up) mask, stretched to fill box (x, y, w, h)."""
    m = gfx.text_mask(lines, style["font"], 96, style)
    m = m.crop(m.getbbox())
    k = float(style.get("slant", 0))
    extra = int(round(k * m.height))
    m = m.transform((m.width + extra, m.height), Image.AFFINE, (1, k, -extra, 0, 1, 0), resample=Image.BICUBIC)
    m = m.crop(m.getbbox())
    w, h = box[2], box[3]
    scale = min(w / m.width, h / m.height)
    nw = min(w, int(m.width * scale * float(style.get("widen", 1.15))))
    return m.resize((nw, max(1, int(m.height * scale))), Image.LANCZOS)


def _place(size, m, box):
    x, y, w, h = box
    out = Image.new("L", size, 0)
    out.paste(m, (x + (w - m.width) // 2, y + (h - m.height) // 2))
    return out


def _flat(im, mask, colour):
    im.paste(Image.new("RGBA", im.size, gfx.colour(colour)), (0, 0), mask.point(lambda v: 255 if v >= 110 else 0))


def action(im, row):
    """Slanted serif caption: white letters, black rim, thin white rim."""
    box = gfx.rect(row["box"], im)
    inner = (box[0] + 3, box[1] + 3, box[2] - 6, box[3] - 6)
    ink = _place(im.size, _mask(row["text"].split("|"), inner, row["style"]), inner)
    _flat(im, gfx.grow(ink, 3), "#ffffff")
    _flat(im, gfx.grow(ink, 2), "#080808")
    _flat(im, ink, "#ffffff")
    return im


def logo(im, row):
    """The title in blue metal: slanted lines, a dark drop edge, a lit top-left bevel and diagonal sheen."""
    x, y, w, h = gfx.rect(row["box"], im)
    lines = row["text"].split("|")
    each = h // len(lines)
    ink = Image.new("L", im.size, 0)
    for n, line in enumerate(lines):
        box = (x + 8 * (len(lines) - 1 - n), y + each * n, w - 8 * (len(lines) - 1), each - 3)
        part = _place(im.size, _mask([line], box, row["style"]), box)
        ink.paste(255, (0, 0), part.point(lambda v: 255 if v >= 110 else 0))
    m = np.array(ink) > 0
    a = np.array(im)

    def shift(mask, dx, dy):
        return np.roll(np.roll(mask, dy, 0), dx, 1)

    for d, c in ((3, "#525252"), (2, "#313131"), (1, "#202020")):
        a[shift(m, d, d)] = gfx.colour(c)
    ramp = ("#004183", "#104a8b", "#295a94", "#416a9c", "#6283ac", "#acb4c5", "#bdcdde", "#d5dee6")
    yy, xx = np.mgrid[:im.height, :im.width]
    phase = (xx + 0.9 * yy) % 96
    level = np.clip(7.5 - np.abs(phase - 52) / 3.6, 0, 7)
    level = np.maximum(level, np.clip(3.5 - ((yy - y) % each) / 4.0, 0, 3))
    level = np.floor(level + ((xx + yy) % 2) * 0.5).clip(0, 7).astype(int)
    for i, c in enumerate(ramp):
        a[m & (level == i)] = gfx.colour(c)
    a[m & ~shift(m, 1, 1)] = gfx.colour("#d5dee6")
    return Image.fromarray(a, "RGBA")
