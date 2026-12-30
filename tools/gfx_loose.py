"""custom= functions of gfx/loose.tsv."""
import gfx


def weave(im, row):
    """Cover area=x,y,w,h with the woven ground beside it: the columns from=x,w of the same rows, repeated. Then the
    row's text."""
    x, y, w, h = (int(v) for v in row["style"]["area"].split(","))
    sx, sw = (int(v) for v in row["style"]["from"].split(","))
    px = im.load()
    clean = im.crop((sx, y, sx + sw, y + h)).load()
    for j in range(h):
        for i in range(w):
            px[x + i, y + j] = clean[i % sw, j]
    gfx.label(im, row)
    return im
