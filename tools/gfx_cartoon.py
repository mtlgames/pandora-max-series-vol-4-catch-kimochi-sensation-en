"""Custom drawing for gfx/cartoon.tsv and gfx/trailer_gocha.tsv (the 'Gocha-Chiru!' cartoon and its trailer)."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx


def _rgb(c):
    return np.array(gfx.colour(c)[:3], np.int16)


def _near(a, colours, tol):
    mask = np.zeros(a.shape[:2], bool)
    for c in colours.split(","):
        mask |= (np.abs(a[..., :3].astype(np.int16) - _rgb(c)).max(2) <= tol) & (a[..., 3] > 0)
    return mask


def _grow(mask, n):
    if not n:
        return mask
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
    return cv2.dilate(mask.astype(np.uint8), k) > 0


def erase(im, row):
    """Remove lettering drawn on art: pixels of `colors` (within `tol`) inside the box, widened by `grow`,
    then filled by `with` (inpaint, or a #colour)."""
    s = row["style"]
    a = np.array(im)
    x, y, w, h = gfx.rect(row["box"], im)
    inside = np.zeros(a.shape[:2], bool)
    inside[max(0, y):y + h, max(0, x):x + w] = True
    mask = _grow(_near(a, s["colors"], int(s.get("tol", 40))) & inside, int(s.get("grow", 2))) & inside
    how = s.get("with", "inpaint")
    if how == "inpaint":
        a[..., :3] = cv2.inpaint(a[..., :3].copy(), mask.astype(np.uint8) * 255, 3, cv2.INPAINT_NS)
        a[..., 3][mask] = 255
    else:
        a[mask] = (0, 0, 0, 0) if how == "none" else gfx.colour(how)
    return Image.fromarray(a, "RGBA").copy()


def splash(im, row):
    """Take the blue Japanese off a splash: each letter pixel (and its white rim) becomes splash or nothing,
    whichever is nearer, and the splash gets its white edge back."""
    a = np.array(im)
    ink = _near(a, "#0000ff", 60)
    mask = _grow(ink, 5) & (ink | _near(a, "#ffffff", 40) | (a[..., 3] == 0))
    mask = _grow(ink, 3) | mask
    water = _near(a, "#00acde", 30) & ~mask
    empty = (a[..., 3] == 0) & ~_grow(ink, 5)
    if water.any():
        to_water = cv2.distanceTransform((~water).astype(np.uint8), cv2.DIST_L2, 3)
        to_empty = cv2.distanceTransform((~empty).astype(np.uint8), cv2.DIST_L2, 3) if empty.any() else to_water + 1e9
        wet = mask & (to_water <= to_empty + 2)
    else:
        wet = np.zeros_like(mask)
    a[mask & ~wet] = (0, 0, 0, 0)
    a[wet] = gfx.colour("#00acde")
    edge = wet & _grow(a[..., 3] == 0, 2)
    a[edge] = gfx.colour("#ffffff")
    return Image.fromarray(a, "RGBA")


def _ink(size, box, text, style):
    """A mask of `size` with the text fitted and centred in box (which may reach outside)."""
    x, y, w, h = box
    lines = text.split("|")
    name = style.get("font", "round")
    top = int(style.get("size", 0))
    pad = sum(int(r.split(":")[0]) for r in style.get("rings", "").split(",") if r)
    for n in ([top] if top else range(96, 6, -1)):
        m = gfx.text_mask(lines, name, n, style)
        m = m.crop(m.getbbox())
        if "rotate" in style:
            m = m.rotate(float(style["rotate"]), expand=True, resample=Image.BICUBIC)
            m = m.crop(m.getbbox())
        if m.width + 2 * pad <= w and m.height + 2 * pad <= h:
            break
    out = Image.new("L", size, 0)
    out.paste(m, (x + (w - m.width) // 2, y + (h - m.height) // 2))
    return out


def rings(im, row):
    """Lettering with any number of outlines: rings=W:#colour,.. from the inside out. The box is in the
    coordinates of the whole word, so one word can span two images."""
    s = row["style"]
    ink = _ink(im.size, tuple(int(v) for v in row["box"].split(",")), row["text"], s)
    total, layers = 0, []
    for r in s.get("rings", "").split(","):
        if r:
            n, c = r.split(":")
            total += int(n)
            layers.insert(0, (gfx.grow(ink, total), c))
    for m, c in [*layers, (ink, s.get("fill", "#ffffff"))]:
        im.paste(Image.new("RGBA", im.size, gfx.colour(c)), (0, 0), m.point(lambda v: 255 if v >= 110 else 0))
    return im


def stroke_lines(im, row):
    """Kerrop-paaa's over- and underline, redrawn: pts=x1:y1:x2:y2;.."""
    d = ImageDraw.Draw(im)
    for seg in row["style"]["pts"].split(";"):
        x1, y1, x2, y2 = (int(v) for v in seg.split(":"))
        for width, c in ((11, "#390810"), (6, "#00ffff")):
            d.line((x1, y1, x2, y2), fill=gfx.colour(c), width=width)
            for x, y in ((x1, y1), (x2, y2)):
                d.ellipse((x - width // 2, y - width // 2, x + width // 2, y + width // 2), fill=gfx.colour(c))
    return im


def _flower(d, x, y, r, petal):
    centres = [(x, y)] + [(x + r * 0.62 * np.cos(t), y + r * 0.62 * np.sin(t))
                          for t in np.arange(6) * np.pi / 3 + 0.3]
    for grow, c in ((2, "#cd7362"), (0, petal)):
        for cx, cy in centres:
            q = r * 0.55 + grow
            d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=gfx.colour(c))
    q = r * 0.42
    d.ellipse((x - q, y - q, x + q, y + q), fill=gfx.colour("#f7e721"))


def logo(im, row):
    """The title logo, 296x120 over two images (off= where this one starts): flowers, letters, and Chiru's head
    taken back from the player's own picture."""
    off = int(row["style"].get("off", 0))
    head = None
    if not off:
        a = np.array(gfx.picture(row["img"]))
        yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
        oval = ((xx - 141) / 15.0) ** 2 + ((yy - 28) / 11.0) ** 2 <= 1
        keep = oval & ~_near(a, "#ffffff,#ff83ac", 10) & (a[..., 3] > 0)
        a[~keep] = 0
        head = Image.fromarray(a, "RGBA")
    big = Image.new("RGBA", (296, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.fontmode = "1"
    for x, y, c in ((22, 78, "#d53908"), (55, 90, "#bd00a4"), (88, 97, "#d53908"), (121, 90, "#21007b"),
                    (154, 96, "#007b10"), (186, 90, "#bd00a4"), (218, 93, "#d53908"), (262, 88, "#21007b"),
                    (249, 101, "#bd00a4")):
        _flower(d, x, y, 21, c)
    word = dict(row, box="4,6,288,86", text="Gocha-Chiru!",
                style={"font": "round", "fill": "#ee6200", "rings": "2:#c51008,5:#ffffff,3:#ff83ac",
                       "rotate": "3"})
    rings(big, word)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(big.crop((off, 0, off + im.width, im.height)), (0, 0))
    if head:
        out.alpha_composite(head, (0, 0))
    return out


def minilogo(im, row):
    """The same logo on the trailer menu's small card."""
    d = ImageDraw.Draw(im)
    for n, c in enumerate(("#c50020", "#bd00a4", "#007b10", "#21007b", "#bd00a4", "#c50020")):
        _flower(d, 7 + n * 9, 25, 5, c)
    for box, text in (("2,2,56,15", "Gocha-"), ("2,15,56,15", "Chiru!")):
        rings(im, dict(row, box=box, text=text,
                       style={"font": "round", "fill": "#ee6200", "rings": "2:#ffffff", "size": "15"}))
    return im


def logo_shadow(im, row):
    """Rebuild 744_87/744_88 (subtractive sky+cloud underlay behind the Gocha-Chiru! logo) masked to our English logo.
    Palette index 15 (#ffffff in 744_41's CLUT) is transparent in the shadow's runtime CLUT; sky pixels stay intact."""
    off = int(row["style"].get("off", 0))
    fg_img = "744_41" if off == 0 else "744_46"
    fg = logo(Image.new("RGBA", im.size, (0, 0, 0, 0)), dict(row, img=fg_img, style={"off": str(off)}))
    fg_a = np.array(fg.getchannel("A")) > 0
    orig = np.array(gfx.picture(row["img"], "744_41").convert("RGBA"))
    pal = [gfx.rgba(c) for c in gfx.palette("744_41")]
    trans = np.array(pal[15], np.uint8)  # index 15 = transparent in runtime CLUT
    sky1, sky4 = np.array(pal[1], np.uint8), np.array(pal[4], np.uint8)
    orig_trans = (orig[..., :3] == trans[:3]).all(axis=2)
    yy, xx = np.mgrid[:orig.shape[0], :orig.shape[1]]
    dither = np.where(((xx + yy) & 1)[..., None] == 0, sky1, sky4)
    out = np.where(fg_a[..., None], np.where(orig_trans[..., None], dither, orig), trans)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def subtitle(im, row):
    """One continuous 265x24 subtitle strip sliced at exact non-overlapping screen spans across 744_86/83/84/85/80."""
    off = int(row["style"]["off"])
    span = int(row["style"].get("span", im.width))
    big = Image.new("RGBA", (265, 24), (0, 0, 0, 0))
    gfx.label(big, dict(row, box="0,0,265,24", style={"font": "sans-cond-b", "size": "18",
                        "fill": "#ffffff", "stroke": "2,#1829a4"}))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(big.crop((off, 0, off + span, im.height)), (0, 0))
    return out
