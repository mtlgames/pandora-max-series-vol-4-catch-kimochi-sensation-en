"""Custom drawing for gfx/trailer_mansion.tsv: slanted brush-like lettering."""
from PIL import Image

import gfx

PAD = 96


def column(im, row):
    """The label read top to bottom, turned a quarter clockwise into the box (which may start above the image)."""
    x, y, w, h = gfx.rect(row["box"], im)
    flat = Image.new("RGBA", (h, w))
    if over := gfx.label(flat, dict(row, box=f"0,0,{h},{w}")):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    turned = flat.transpose(Image.ROTATE_270)
    im.paste(turned, (x, y), turned)


def brush(im, row):
    """The row's label, sheared like the trailer's calligraphy (style shear=, default 0.25).

    Drawn on a padded canvas, so a caption cut across several images (box at a negative x) still joins."""
    x, y, w, h = gfx.rect(row["box"], im)
    shear = float(row["style"].get("shear", 0.25))
    left = PAD + max(0, -x)
    big = Image.new("RGBA", (left + max(im.width, x + w) + PAD, im.height + 2 * PAD))
    if over := gfx.label(big, dict(row, box=f"{x + left},{y + PAD},{w},{h}")):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    mid = y + PAD + h / 2
    big = big.transform(big.size, Image.AFFINE, (1, shear, -shear * mid, 0, 1, 0), resample=Image.NEAREST)
    im.alpha_composite(big.crop((left, PAD, left + im.width, PAD + im.height)))
