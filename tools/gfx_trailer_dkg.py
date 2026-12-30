"""Custom drawing for gfx/trailer_dkg.tsv: the Dragon Knights Glorious trailer's captions and character cards."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

NAME_TOP = 176 # on the character cards only the name lettering and the art's lower edge lie below this row


def _rects(spec):
    return [tuple(int(v) for v in r.split(",")) for r in spec.split(";") if r]


def _inpaint(im, mask, grow):
    a = np.array(im)
    m = mask.astype(np.uint8) * 255
    if grow:
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=grow)
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), m, 3, cv2.INPAINT_NS)
    return Image.fromarray(a, "RGBA")


def _grey(a):
    rgb = a[..., :3].astype(int)
    return (rgb.max(-1) - rgb.min(-1) <= 28) & (rgb.max(-1) >= 8)


def _crumbs(a, mask, inside, size):
    """mask plus the specks of the lettering left on black: what stays lit inside, in pieces under `size` pixels."""
    lit = (a[..., :3].max(-1) >= 8) & ~mask
    _, labels, stats, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8), connectivity=8)
    small = stats[:, cv2.CC_STAT_AREA] < size
    small[0] = False
    return mask | (small[labels] & inside)


def whites(im, row):
    """Remove the white (grey-smoothed) description inside rects=x,y,w,h;.. and fill it from around."""
    a = np.array(im)
    inside = np.zeros(a.shape[:2], bool)
    for x, y, w, h in _rects(row["style"]["rects"]):
        inside[y:y + h, x:x + w] = True
    # only grey next to bright grey: dark greyish art (hair) stays
    bright = _grey(a) & (a[..., :3].max(-1) > 140) & inside
    near = cv2.dilate(bright.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    mask = cv2.dilate((_grey(a) & inside & near).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    return _inpaint(im, _crumbs(a, mask, inside, 12), 0)


def unname(im, row):
    """Remove a card's gradient name: the palette indices used below NAME_TOP and nowhere above it, inside the
    box, minus keep=x,y,w,h;.. (art with colours of its own). grey=1: a silver name, found by colour instead."""
    s = row["style"]
    t = gfx.tim(row["img"])
    index = np.array(list(t.pixels()), np.int32).reshape(t.h, t.w)
    mask = ~np.isin(index, np.unique(index[:NAME_TOP]))
    if "grey" in s:
        mask = _grey(np.array(im))
    if "green" in s:  # a green name over a red sash that has colours of its own below NAME_TOP too
        rgb = np.array(im).astype(int)
        mask &= (rgb[..., 1] > rgb[..., 0] + 8)
    inside = np.zeros(mask.shape, bool)
    x, y, w, h = gfx.rect(row["box"], im)
    inside[y:y + h, x:x + w] = True
    for x, y, w, h in _rects(s.get("keep", "")):
        inside[y:y + h, x:x + w] = False
    mask = cv2.dilate((mask & inside).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=int(s.get("grow", 1))) > 0
    out = _inpaint(im, _crumbs(np.array(im), mask, inside, 40), 0)
    if "shape" in s:  # IMG,x,y: the portrait alone, so what the name covered outside the figure goes black
        img, ox, oy = s["shape"].split(",")
        figure = Image.new("L", im.size, 0)
        figure.paste(gfx.picture(img).getchannel("A"), (int(ox), int(oy)))
        a = np.array(out)
        a[inside & mask & (np.array(figure) == 0), :3] = 0
        a[inside & (np.array(figure) == 0) & (a[..., :3].max(-1) < 100), :3] = 0
        a[:, : int(ox)][inside[:, : int(ox)], :3] = 0
        out = Image.fromarray(a, "RGBA")
    return out


def _line_mask(text, font, sx, sy, shear):
    """One line as an L mask; every line of a block shares the same height and baseline."""
    box = font.getbbox("Ay(|")
    w = int(font.getlength(text)) + 4
    m = Image.new("L", (w, box[3] - box[1] + 2), 0)
    ImageDraw.Draw(m).text((2, 1 - box[1]), text, font=font, fill=255)
    m = m.resize((max(1, round(w * sx)), max(1, round(m.height * sy))), Image.BILINEAR if sy > 1.5 else Image.LANCZOS)
    if shear:
        extra = int(round(shear * m.height))
        m = m.transform((m.width + extra, m.height), Image.AFFINE, (1, shear, -extra, 0, 1, 0), Image.BICUBIC)
    return m


def _paint(im, mask, colour):
    """Lay an image-sized ink mask in a colour (or an array of colours). Over nothing ink is whole or absent."""
    a = np.array(im).astype(np.float32)
    m = np.array(mask).astype(np.float32)[..., None] / 255
    c = np.broadcast_to(np.array(colour, np.float32), a.shape).copy()
    clear = a[..., 3:] < 128
    blend = a[..., :3] * (1 - m) + c[..., :3] * m
    hard = (m >= 0.43) & clear
    a[..., :3] = np.where(clear, np.where(hard, c[..., :3], a[..., :3]), blend)
    a[..., 3:] = np.where(hard, 255, a[..., 3:])
    return Image.fromarray(np.rint(a).astype(np.uint8), "RGBA")


def lines(im, row):
    """A block of lettering. The box is the whole caption's, so its x may be negative on a later piece of a
    caption cut over several images. Lines are "|"; {word} takes the hl= colour. size= is the largest;
    a long line is condensed (all lines alike) down to 0.72, then the size drops. sy= stretches the letters
    upwards, italic= shears, grad=#top,#bottom, ring=W:#colour,.. outlines from the inside out."""
    s = row["style"]
    x, y, w, h = (int(v) for v in row["box"].split(","))
    text = row["text"].split("|")
    plain = [t.replace("{", "").replace("}", "") for t in text]
    rings = [(int(n), c) for n, c in (r.split(":") for r in s.get("ring", "").split(",") if r)]
    pad = sum(n for n, _ in rings)
    sy, shear = float(s.get("sy", 1)), float(s.get("italic", 0))
    pitch = h / len(text)
    size = int(s.get("size", 16))
    while True:
        font = gfx.font(s.get("font", "serif-b"), size)
        tall = _line_mask("A", font, 1, sy, 0).height
        room = w - 2 * pad - shear * tall
        sx = min(float(s.get("xscale", 1)), room / max(font.getlength(t) + 4 for t in plain))
        if sx >= float(s.get("minx", 0.72)) or size <= 9:
            break
        size -= 1
    ink, marked = Image.new("L", im.size, 0), Image.new("L", im.size, 0)
    ramp = np.zeros((im.height, im.width, 4), np.float32)
    for n, (raw, t) in enumerate(zip(text, plain)):
        m = _line_mask(t, font, sx, sy, shear)
        align = s.get("align", "c")
        left = x + {"l": pad, "c": (w - m.width) // 2, "r": w - m.width - pad}[align]
        top = y + int(round(n * pitch + (pitch - m.height) / 2))
        ink.paste(255, (left, top), m)
        if "{" in raw:
            before, rest = raw.split("{", 1)
            word = rest.split("}")[0]
            a, b = (int(font.getlength(v) * sx) + 2 for v in (before, before + word))
            marked.paste(255, (left + a, top), m.crop((a, 0, b, m.height)))
        if "grad" in s:
            c0, c1 = (np.array(gfx.colour(c), np.float32) for c in s["grad"].split(","))
            for j in range(max(0, top), min(im.height, top + m.height)):
                k = min(1, max(0, (j - top - m.height * 0.2) / (m.height * 0.6)))
                ramp[j] = c0 * (1 - k) + c1 * k
    total, layers = 0, []
    for n, c in rings:
        total += n
        layers.insert(0, (gfx.grow(ink.point(lambda v: 255 if v >= 110 else 0), total), c))
    for m, c in layers:
        im = _paint(im, m, gfx.colour(c))
    im = _paint(im, ink, ramp if "grad" in s else gfx.colour(s.get("fill", "#ffffff")))
    if "hl" in s:
        im = _paint(im, marked, gfx.colour(s["hl"]))
    return im
