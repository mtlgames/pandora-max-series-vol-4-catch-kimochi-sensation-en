"""custom= function of gfx/cards.tsv: lettering laid over a picture."""
import random

import gfx


def overprint(im, row):
    """Take lettering (the ink=#..,#.. colours and a 1 px rim) off a textured picture inside area=x,y,w,h.

    Each removed pixel takes the colour of a random untouched pixel nearby, which keeps the grain of the
    plate and of the drawing behind it (a smooth inpaint would leave a blurred band). Then the row's text.
    """
    style = row["style"]
    x, y, w, h = (int(v) for v in style["area"].split(","))
    inks = [gfx.colour(c) for c in style["ink"].split(",")]
    px = im.load()

    dark = int(style.get("dark", 0))  # also ink: every channel below this
    skip = {gfx.colour(c) for c in style["skip"].split(",")} if "skip" in style else set()  # never sampled
    rim = int(style.get("rim", 1))

    def near(p):
        return p[3] and (max(p[:3]) < dark or any(sum((a - b) ** 2 for a, b in zip(p[:3], c[:3])) < 700 for c in inks))

    core = [(i, j) for j in range(y, y + h) for i in range(x, x + w) if near(px[i, j])]
    grow = range(-rim, rim + 1)
    mask = {(i + a, j + b) for i, j in core for a in grow for b in grow if px[i + a, j + b][3]}
    old, rng = im.copy().load(), random.Random(4)
    for i, j in sorted(mask):
        for r in range(3, 30):
            pool = [(a, b) for a in range(max(0, i - r), min(im.width, i + r + 1))
                    for b in range(max(0, j - r), min(im.height, j + r + 1))
                    if (a, b) not in mask and old[a, b][3] and old[a, b] not in skip]
            if len(pool) >= 6:
                px[i, j] = old[rng.choice(pool)]
                break
    gfx.label(im, row)
    return im
