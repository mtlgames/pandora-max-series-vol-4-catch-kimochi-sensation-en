"""custom= functions of gfx/names.tsv: the name-entry tabs and text on mottled panels."""
import gfx


def panel(im, row):
    """Replace the Japanese inside area=x,y,w,h[;..] with the mottled ground, then draw the row's text.

    Only pixels that are not ground colours (bg=#..,#..) are replaced, each from the clean rectangle
    tex=IMG:x,y,w,h tiled over the picture, so untouched ground stays as it was.
    """
    style = row["style"]
    if "area" in style:
        src, _, at = style["tex"].partition(":")
        x, y, w, h = (int(v) for v in at.split(","))
        tex = gfx.picture(src).crop((x, y, x + w, y + h)).load()
        ground = {gfx.colour(c) for c in style["bg"].split(",")}
        px = im.load()
        for spec in style["area"].split(";"):
            ax, ay, aw, ah = (int(v) for v in spec.split(","))
            for j in range(ay, min(im.height, ay + ah)):
                for i in range(ax, min(im.width, ax + aw)):
                    if px[i, j] not in ground:
                        px[i, j] = tex[i % w, j % h]
    if row["text"]:
        gfx.label(im, row)
    return im


# 5x6 capitals, only the letters the four tabs use
GLYPHS = {
    "A": ".###. #...# #...# ##### #...# #...#",
    "G": ".#### #.... #..## #...# #...# .####",
    "H": "#...# #...# ##### #...# #...# #...#",
    "I": "### .#. .#. .#. .#. ###",
    "J": "..### ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. ###.. #..#. #...# #...#",
    "L": "#... #... #... #... #... ####",
    "N": "#...# ##..# #.#.# #..## #...# #...#",
    "R": "####. #...# ####. #.#.. #..#. #...#",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#..",
}
INK, SHADE = "#ffff00", "#392062"
FACE = ["#b494ff", "#ac83ff", "#a473ff", "#9462f6", "#8352de"]


def tab(im, row):
    """One 32x16 bevelled plate (the Japanese had two squares) with the row's text in one or two lines."""
    old = im.copy().load()
    px = im.load()
    # columns of the plate: the left square's edge, a repeated middle, the right square's edge
    col = {i: i if i < 3 else (i if i >= 28 else 3 + (i % 2)) for i in range(32)}
    for j in (0, 13, 14, 15):
        for i in range(32):
            px[i, j] = old[col[i], j]
    for j in range(1, 13):
        px[0, j] = old[0, j]
        px[30, j] = gfx.colour("#734abd")
        px[31, j] = gfx.colour(SHADE)
        for i in range(1, 30):
            t = (i / 29 + j / 12) / 2 * (len(FACE) - 1)
            k = int(t) + (1 if t % 1 > (0.75 if (i + j) % 2 else 0.25) else 0)
            px[i, j] = gfx.colour(FACE[min(k, len(FACE) - 1)])
    lines = row["text"].split("|")
    tall = 1 if len(lines) == 2 else 2
    top = 1 if len(lines) == 2 else 2
    for n, word in enumerate(lines):
        rows = [GLYPHS[c].split() for c in word]
        width = sum(len(g[0]) + 1 for g in rows) - 1
        x = (31 - width) // 2
        y = top + n * 7
        ink = []
        for g in rows:
            ink += [(x + i, y + j * tall + k) for j, line in enumerate(g) for i, c in enumerate(line)
                    if c == "#" for k in range(tall)]
            x += len(g[0]) + 1
        for i, j in ink:
            px[i + 1, j + 1] = gfx.colour(SHADE)
        for i, j in ink:
            px[i, j] = gfx.colour(INK)
    return im
