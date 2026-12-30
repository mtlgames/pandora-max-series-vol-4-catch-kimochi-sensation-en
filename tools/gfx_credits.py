"""Custom drawing for gfx/credits.tsv: the tall slanted voice actor names."""
from PIL import Image

import gfx

SLANT = 0.22      # x shift per pixel of height
TALL = 1.5        # vertical stretch of the letters


def _slanted(w, h, row):
    """The name, stretched and sheared, centred in a w x h transparent picture."""
    lean = int(SLANT * h) // 2 + 1
    inner = w - 2 * lean
    style = {k: v for k, v in row["style"].items() if k != "custom"}
    # one tall line when it stays large; else given name over family name, hardly stretched
    tries = [(row["text"], TALL, size) for size in range(22, 13, -1)]
    two = row["text"].replace(" ", "|")
    tries += [(two, 1.05, size) for size in range(16, 9, -1)]
    for text, tall_by, size in tries:
        probe = Image.new("RGBA", (inner, int(h / tall_by)), (0, 0, 0, 0))
        if not gfx.label(probe, dict(row, text=text, box="all", style=dict(style, size=str(size), spacing="0"))):
            break
    else:
        raise ValueError(f"{row['img']}: {row['text']!r} does not fit")
    tall = probe.resize((inner, h), Image.BICUBIC)
    wide = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wide.paste(tall, (lean, 0))
    out = wide.transform((w, h), Image.AFFINE, (1, SLANT, -SLANT * h / 2, 0, 1, 0), Image.BICUBIC)
    out.putalpha(out.getchannel("A").point(lambda v: 255 if v >= 128 else 0))
    return out


def va(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    if im.size == (192, 20):
        # the game shows this 96x40 name stored as two 96x20 halves side by side
        name = _slanted(96, 40, row)
        im.alpha_composite(name.crop((0, 0, 96, 20)), (0, 0))
        im.alpha_composite(name.crop((0, 20, 96, 40)), (96, 0))
    else:
        im.alpha_composite(_slanted(w, h, row), (x, y))
    return im
