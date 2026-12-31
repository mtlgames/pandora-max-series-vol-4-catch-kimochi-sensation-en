"""Vol. 2 Q&A guide: flowed answer pages, question strips cut across several images, and the banner."""
from PIL import Image, ImageDraw

import gfx

PITCH = 15  # line pitch of the Japanese pages
INDENT = 9  # hanging indent of "- " and numbered lines


def _wrap(text, width):
    """[(indent, line)] of the "|"-separated paragraphs."""
    f, out = gfx.font("sans-cond-b", 12), []
    for para in text.split("|"):
        body = para.lstrip(" ")
        lead = INDENT if len(body) < len(para) else 0
        hang = lead + (INDENT if body.startswith("- ") or body[1:3] == ": " else 0)
        line, indent = "", lead
        for word in body.split(" "):
            trial = f"{line} {word}" if line else word
            if line and indent + f.getlength(trial) > width:
                out.append((indent, line))
                line, indent = word, hang
            else:
                line = trial
        out.append((indent, line))
    return out


def _paint(im, mask, fill, under=None, shadow=None):
    """Ink whole or absent: fill over an optional grown outline or an offset shadow."""
    mask = mask.point(lambda v: 255 if v >= 110 else 0)
    if shadow:
        moved = Image.new("L", mask.size, 0)
        moved.paste(mask, (1, 1))
        im.paste(Image.new("RGBA", im.size, gfx.colour(shadow)), (0, 0), moved)
    if under:
        colour, n = under
        im.paste(Image.new("RGBA", im.size, gfx.colour(colour)), (0, 0), gfx.grow(mask, n))
    im.paste(Image.new("RGBA", im.size, gfx.colour(fill)), (0, 0), mask)
    return im


def page(im, row):
    """One image's share of an answer: box = x,y of its first line; from = the first line it shows."""
    x, y, w, h = gfx.rect(row["box"], im)
    w = min(w, 224 - x)
    lines = _wrap(row["text"], w)
    first, count = int(row["style"].get("from", 0)), (im.height - y + 3) // PITCH
    total = int(row["style"].get("end", first + count))
    if len(lines) > total:
        raise ValueError(f"{row['img']}: {len(lines)} lines, room for {total}")
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.fontmode = "1"
    for n, (indent, line) in enumerate(lines[first:first + count]):
        d.text((x + indent, y + n * PITCH + 10), line, font=gfx.font("sans-cond-b", 12), fill=255, anchor="ls")
    return _paint(im, mask, "#f6f6f6", shadow="#525a5a")


def question(im, row):
    """box = this image's offset in the whole strip, y of the number line, strip width; text = Qn|line|line."""
    off, top, width, _ = (int(v) for v in row["box"].split(","))
    number, *lines = row["text"].split("|")
    canvas = Image.new("L", (width, im.height), 0)
    size = int(row["style"].get("size", 13))
    for n, line in enumerate([number, *lines]):
        x = 5 if n == 0 else 14
        m = gfx.text_mask([line], "serif-b", size, {"align": "l", "aa": "0"})
        if x + m.width > width - 1:
            raise ValueError(f"{row['img']}: {line!r} is {x + m.width - width + 1} px too wide")
        # text_mask keeps a common line box, so baselines agree between lines
        canvas.paste(255, (x, top + n * PITCH - 1), m.point(lambda v: 255 if v >= 110 else 0))
        if top + n * PITCH - 1 + (m.getbbox() or (0, 0, 0, 0))[3] > im.height - 1:
            raise ValueError(f"{row['img']}: {line!r} falls off the bottom")
    part = canvas.crop((off - 3, 0, off + im.width + 3, im.height))
    wide = Image.new("RGBA", part.size, (0, 0, 0, 0))
    _paint(wide, part, "#ffffff", under=("#4a5252", 2))
    return wide.crop((3, 0, 3 + im.width, im.height))


def banner(im, row):
    """The stone banner in three 80 px pieces: take the old letters out, letter the whole strip, cut it back."""
    import cv2
    import numpy as np
    pieces = [gfx.picture(f"62903_{n:02d}") for n in (2, 3, 4)]
    whole = Image.new("RGBA", (240, 36))
    for n, p in enumerate(pieces):
        whole.paste(p, (80 * n, 0))
    rgb = np.array(whole.convert("RGB")).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = ((r + g + b < 420) | (b > g + 15)).astype("uint8") * 255
    keep = np.zeros_like(ink)
    keep[6:30, 33:208] = 255
    ink = cv2.dilate(ink & keep, np.ones((3, 3), "uint8"))
    done = cv2.inpaint(rgb.astype("uint8"), ink, 3, cv2.INPAINT_TELEA)
    whole = Image.fromarray(done).convert("RGBA")
    m = gfx.text_mask([row["text"]], "serif-b", 14, {"align": "l"})
    m = m.crop(m.getbbox())
    width = min(m.width, 188)
    m = m.resize((width, m.height), Image.LANCZOS)
    mask = Image.new("L", whole.size, 0)
    top = 11
    mask.paste(m, (120 - width // 2, top))
    mask = mask.point(lambda v: 255 if v >= 110 else 0)
    half = top + m.height // 2
    for colour, box in (("#5a4131", (0, 0, 240, half)), ("#5a5294", (0, half, 240, 36))):
        whole.paste(Image.new("RGBA", (box[2], box[3] - box[1]), gfx.colour(colour)), box[:2], mask.crop(box))
    off = int(row["style"]["off"])
    return whole.crop((off, 0, off + 80, 36))
