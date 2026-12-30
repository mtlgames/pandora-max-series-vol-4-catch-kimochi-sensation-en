"""Custom drawing for gfx/extras.tsv."""
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx


def _near(rgb, colours, tol):
    hit = np.zeros(rgb.shape[:2], bool)
    for c in colours.split(","):
        ref = np.array(gfx.colour(c)[:3], int)
        hit |= np.abs(rgb - ref).max(axis=2) <= tol
    return hit


def wipe(im, row):
    """Remove lettering inside area=x,y,w,h[;x,y,w,h], then draw the row's text if it has any.

    Lettering is: pixels near `ink=` colours, or not near `keep=` colours, or darker than `dark=`,
    or lighter than `light=`. `how=inpaint` (default), `tex` (random background pixels of the same row)
    or `none` (transparent).
    """
    st = row["style"]
    arr = np.array(im)
    rgb = arr[:, :, :3].astype(int)
    lum = rgb @ np.array([3, 6, 1]) // 10
    tol = int(st.get("tol", 40))
    hit = np.zeros(lum.shape, bool)
    if "ink" in st:
        hit |= _near(rgb, st["ink"], tol)
    if "keep" in st:
        hit |= ~_near(rgb, st["keep"], tol)
    if "dark" in st:
        hit |= lum < int(st["dark"])
    if "light" in st:
        hit |= lum > int(st["light"])
    if "halo" in st:  # outline colour, only where it touches the lettering
        by_ink = cv2.dilate(hit.astype("uint8"), np.ones((3, 3), "uint8"), iterations=2).astype(bool)
        hit |= _near(rgb, st["halo"], tol) & by_ink
    hit &= arr[:, :, 3] > 0
    area = np.zeros(lum.shape, bool)
    for spec in st["area"].split(";"):
        x, y, w, h = (int(v) for v in spec.split(","))
        area[y:y + h, x:x + w] = True
    hit &= area
    if n := int(st.get("grow", 1)):
        hit = cv2.dilate(hit.astype("uint8"), np.ones((3, 3), "uint8"), iterations=n).astype(bool) & area
    how = st.get("how", "inpaint")
    if how == "none":
        arr[hit] = 0
    elif how == "tex":
        rng = random.Random(row["img"])
        out = arr.copy()
        clean = area & ~hit & (arr[:, :, 3] > 0)
        for y, x in zip(*np.nonzero(hit)):
            near = []
            reach = 8
            while not near and reach <= 512:
                near = [(j, i) for j in range(max(0, y - 1), min(im.height, y + 2))
                        for i in range(max(0, x - reach), min(im.width, x + reach + 1)) if clean[j, i]]
                reach *= 2
            if near:
                out[y, x] = arr[rng.choice(near)]
        arr = out
    else:
        done = cv2.inpaint(arr[:, :, :3].copy(), hit.astype("uint8") * 255, 3, cv2.INPAINT_TELEA)
        arr[:, :, :3][hit] = done[hit]
    out = Image.fromarray(arr, "RGBA").copy()
    if row["text"]:
        gfx.label(out, row)
    return out


def span(im, row):
    """A label across several sprites: draw on a wide canvas (wide=W,H), keep this sprite's window (at=X,Y)."""
    w, h = (int(v) for v in row["style"]["wide"].split(","))
    x, y = (int(v) for v in row["style"]["at"].split(","))
    canvas = Image.new("RGBA", (w, h))
    canvas.paste(im, (x, y))
    gfx.label(canvas, row)
    return canvas.crop((x, y, x + im.width, y + im.height))


def arc(im, row):
    """Lettering on a curved band: path=x0,y0,xm,ym,x1,y1 is the middle line, band=width,#colour."""
    st = row["style"]
    x0, y0, xm, ym, x1, y1 = (float(v) for v in st["path"].split(","))
    fit = np.polyfit([x0, xm, x1], [y0, ym, y1], 2)
    d = ImageDraw.Draw(im)
    wide, colour = st["band"].split(",")
    pts = [(x0 + (x1 - x0) * k / 40, float(np.polyval(fit, x0 + (x1 - x0) * k / 40))) for k in range(41)]
    r = int(wide) / 2
    for px, py in pts:
        d.ellipse((px - r, py - r, px + r, py + r), fill=gfx.colour(colour))
    name, size = st.get("font", "sans-cond-b"), int(st["size"])
    face = gfx.font(name, size)
    text = row["text"]
    x = (x0 + x1) / 2 - face.getlength(text) / 2
    if size < 11:
        d.fontmode = "1"
    top = face.getbbox("H")
    mid = (top[1] + top[3]) / 2
    for c in text:
        w = face.getlength(c)
        y = float(np.polyval(fit, x + w / 2))
        d.text((round(x), round(y - mid)), c, font=face, fill=gfx.colour(st.get("fill", "#000000")))
        x += w
    return im
