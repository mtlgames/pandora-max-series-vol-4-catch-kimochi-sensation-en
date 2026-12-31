"""Custom drawing for gfx/trailer_pupa.tsv."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx_trailer_mansion import brush, column  # noqa: F401

# the mansion silhouette behind the logo of 62324_03
HOUSE = [(122, 24), (150, 24), (158, 19), (164, 22), (175, 19), (181, 15), (186, 20), (192, 19), (195, 23), (204, 23),
         (205, 76), (122, 76)]
PERIOD = 9  # its windows repeat every so many pixels


def unlogo(im, row):
    """Takes the Japanese logo off its white card and rebuilds the mansion behind it from the parts left visible."""
    rgb = np.array(im.convert("RGB"))
    r, g, b = (rgb[..., n].astype(int) for n in range(3))
    ink = ((r > g + 25) & (r > b + 15)) | (rgb.max(axis=2) < 14)
    ink = cv2.dilate(ink.astype("uint8"), np.ones((3, 3), "uint8")).astype(bool)
    shape = Image.new("L", im.size, 0)
    ImageDraw.Draw(shape).polygon(HOUSE, fill=255)
    house = np.array(shape) > 0
    seen = house & ~ink & (rgb.max(axis=2) < 170)
    card = np.full_like(rgb, 255)
    tone = rgb[seen].mean(axis=0)
    for y in range(rgb.shape[0]):
        if seen[y].sum() > 3:
            tone = np.median(rgb[y][seen[y]], axis=0)
        for x in np.flatnonzero(house[y]):
            shifts = (x + side * k * PERIOD for k in range(10) for side in (1, -1))
            at = next((i for i in shifts if 0 <= i < rgb.shape[1] and seen[y, i]), None)
            card[y, x] = tone if at is None else rgb[y, at]
    im.paste(Image.fromarray(card).convert("RGBA"))


# where the wallpaper's small Japanese subtitle repeats: left x, width, top rows
BANDS = [(73, 130, (0, 55, 112, 169, 227)), (199, 124, (19, 77, 134, 192)), (-55, 128, (24, 82, 139, 197))]
TALL = 12


def wallpaper(im, row):
    """Replaces the tiled subtitle of the 'Catch!' wallpaper, darkening the checks under the English."""
    rgb = np.array(im.convert("RGB"))
    clean = cv2.morphologyEx(rgb, cv2.MORPH_CLOSE, np.ones((5, 5), "uint8"))
    thin = (clean[..., 1].astype(int) - rgb[..., 1]) > 5
    out = rgb.copy()
    f = gfx.font("hand", 12)
    text = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(text)
    d.fontmode = "1"
    for x, w, tops in BANDS:
        for y in tops:
            height = 8 if y == 0 else TALL
            area = (slice(y, y + height), slice(max(0, x), x + w))
            out[area] = np.where(thin[area][..., None], clean[area], out[area])
            box = f.getbbox(row["text"])
            d.text((x + (w - box[2]) // 2, y - 1 if y else -4), row["text"], font=f, fill=255)
    letters = np.array(text) > 0
    out[letters] = (out[letters] * np.array([1.0, 0.6, 0.6])).astype("uint8")
    im.paste(Image.fromarray(out).convert("RGBA"))


def title(im, row):
    """Horizontal gothic title 'PUPA OF / DARKNESS' sliced at true screen offsets (0, 52, 106 across 4px/6px gaps).
    Each letter is placed individually so every inter-letter gap is uniform across the three 48 px sprites."""
    off = int(row["style"]["off"])
    canvas = Image.new("RGBA", (154, 128), (0, 0, 0, 0))
    # Both lines share the exact same horizontal span (0..136, centre ~68) across [0..47], [52..99], [106..153]
    letters = [
        # PUPA OF: P(0..15) U(25..41) | P(52..67) A(76..92) | O(106..119) F(126..138)  -> span 0..138, mid=69
        ("P", 0, 10, 16, 42), ("U", 25, 10, 17, 42),
        ("P", 52, 10, 16, 42), ("A", 76, 10, 17, 42),
        ("O", 106, 10, 14, 42), ("F", 126, 10, 13, 42),
        # DARKNESS: D(0..12) A(18..30) R(36..48) | K(53..65) N(70..82) E(88..100) | S(106..118) S(124..136) -> span 0..136, mid=68
        ("D", 0, 86, 12, 36), ("A", 18, 86, 12, 36), ("R", 36, 86, 12, 36),
        ("K", 53, 86, 12, 36), ("N", 70, 86, 12, 36), ("E", 88, 86, 12, 36),
        ("S", 106, 86, 12, 36), ("S", 124, 86, 12, 36),
    ]
    f = gfx.font("serif-b", 60)
    _, top_ref, _, bot_ref = f.getbbox("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    for ch, x, y, w, h in letters:
        l, _, r, _ = f.getbbox(ch)
        m = Image.new("L", (r - l, bot_ref - top_ref), 0)
        ImageDraw.Draw(m).text((-l, -top_ref), ch, font=f, fill=255)
        m = m.resize((w, h), Image.LANCZOS)
        pad = 1
        big = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad), 0)
        big.paste(m, (pad, pad))
        ring = gfx.grow(big, pad).point(lambda v: 255 if v >= 110 else 0)
        canvas.paste(Image.new("RGBA", big.size, gfx.colour("#101010")), (x - pad, y - pad), ring)
        canvas.paste(Image.new("RGBA", big.size, gfx.colour("#ffffff")), (x - pad, y - pad),
                     big.point(lambda v: 255 if v >= 110 else 0))
    return canvas.crop((off, 0, off + im.width, im.height))
