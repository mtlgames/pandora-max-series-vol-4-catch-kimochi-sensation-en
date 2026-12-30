"""Pencil notes on the concept-art pages. A page may be two images side by side, so every
coordinate in a row is a page coordinate and style off=N is this image's left edge on the page."""
from PIL import Image, ImageDraw

import gfx


def note(image, row):
    """Paint the dark pixels of wipe=x,y,w,h;.. with paper, write the row's text in box, draw strike=x1,y1,x2,y2."""
    style = row["style"]
    off = int(style.get("off", 0))
    paper = max(image.getcolors(4096))[1]
    luma = lambda c: (c[0] * 299 + c[1] * 587 + c[2] * 114) // 1000
    dark = luma(paper) - int(style.get("thr", 7))
    px = image.load()
    for spec in filter(None, style.get("wipe", "").split(";")):
        x, y, w, h = map(int, spec.split(","))
        for j in range(max(y, 0), min(y + h, image.height)):
            for i in range(max(x - off, 0), min(x - off + w, image.width)):
                if luma(px[i, j]) < dark:
                    px[i, j] = paper
    pad = 320
    wide = Image.new("RGBA", (image.width + 2 * pad, image.height), paper)
    wide.paste(image, (pad, 0))
    if row["text"]:
        x, y, w, h = map(int, row["box"].split(","))
        if over := gfx.label(wide, dict(row, box=f"{x - off + pad},{y},{w},{h}")):
            raise ValueError(f"line {row['line']}: {row['text']!r} is {over} px too big for its box")
    if "strike" in style:
        x1, y1, x2, y2 = map(int, style["strike"].split(","))
        ImageDraw.Draw(wide).line((x1 - off + pad, y1, x2 - off + pad, y2), fill=gfx.colour(style["fill"]))
    return wide.crop((pad, 0, pad + image.width, image.height))
