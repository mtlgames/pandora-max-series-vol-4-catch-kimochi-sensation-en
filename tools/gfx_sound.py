"""Custom drawing for gfx/sound.tsv."""
from PIL import Image, ImageDraw

import gfx
from gfx_extras import wipe  # noqa: F401  (the title sheet uses it)


def titles(im, row):
    """One sheet of the track list: "|" separates rows of 16 px; an empty entry leaves its row alone."""
    face = gfx.font("sans-cond-b", 14)
    x, room = 27, im.width - 28
    for n, text in enumerate(row["text"].split("|")):
        if not text:
            continue
        line = Image.new("L", (int(face.getlength(text)) + 4, 16), 0)
        ImageDraw.Draw(line).text((1, 13), text, font=face, fill=255, anchor="ls")
        if line.width > room:
            line = line.resize((room, 16), Image.LANCZOS)
        ink = Image.new("RGBA", line.size, gfx.colour(row["style"].get("fill", "#de7b20")))
        ground = im.crop((x, 16 * n, x + line.width, 16 * n + 16))
        im.paste(Image.composite(ink, ground, line), (x, 16 * n))
    return im
