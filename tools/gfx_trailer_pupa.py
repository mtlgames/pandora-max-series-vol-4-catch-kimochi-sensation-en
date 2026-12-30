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
