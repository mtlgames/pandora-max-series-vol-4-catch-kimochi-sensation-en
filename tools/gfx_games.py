"""Custom erasers for gfx/games.tsv: lettering painted over textured or speckled backgrounds."""
import random

import gfx

# which pixels of an image are old lettering (the rest is background texture)
INK = {
    "quiz": lambda r, g, b: not (r > 150 and g > 150 and b < 100),       # purple and black on yellow
    "rainbow": lambda r, g, b: g < 150,                                   # red and black on yellow
    "race": lambda r, g, b: g < 110,                                      # red and black on orange
    "foresight": lambda r, g, b: r < 150,                                 # near black on pink
    "button": lambda r, g, b: b > r or r < 110,                           # blue and black on gold
}


def scrub(im, row):
    """Replace the old letters inside the box with background pixels picked from close by."""
    ink = INK[row["style"]["ink"]]
    x, y, w, h = gfx.rect(row["box"], im)
    px = im.load()
    old = set()
    for j in range(y, min(im.height, y + h)):
        for i in range(x, min(im.width, x + w)):
            r, g, b, a = px[i, j]
            if a and ink(r, g, b):
                old.add((i, j))
    grow = int(row["style"].get("grow", "1"))
    for _ in range(grow):
        near = {(i + dx, j + dy) for i, j in old for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        old |= {(i, j) for i, j in near if 0 <= i < im.width and 0 <= j < im.height and px[i, j][3]}
    good = {(i, j) for j in range(im.height) for i in range(im.width)
            if (i, j) not in old and px[i, j][3] and not ink(*px[i, j][:3])}
    rng = random.Random(1)
    picks = {}
    for i, j in sorted(old):
        for reach in (4, 7, 11, 18, 40, 100):
            found = [(a, b) for a in range(i - reach, i + reach + 1) for b in range(j - reach, j + reach + 1)
                     if (a, b) in good]
            if len(found) >= 6:
                break
        picks[i, j] = px[rng.choice(found)]
    for at, c in picks.items():
        px[at] = c
    return im
