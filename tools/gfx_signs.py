"""custom= functions of gfx/signs.tsv: signs, plates and shirts inside pictures, seen at an angle.

sign: quad=x1,y1,..,x4,y4 the corners the words fill (top left, top right, bottom right, bottom left; may leave the
  picture). Before that the old letters go:
  wipe=x1,y1,..  polygon they stand in (default: quad); board=#colour paints the whole polygon, else only the ink in it,
  ink=dark:N | light:N | vivid:N | any  what counts as ink there (brightness under or over N; colourfulness over N),
  widened by a pixel and filled from around it; keep=N leaves pixels with every channel over N alone (the white frame
  drawn over some pictures).
  bend=N bows the words upwards by N pixels in the middle (the arch); turn=180 upside down. flat=0.6 mixes the words with the ground.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

BIG = 8
# 3x5 letters for plates too small for a font
TINY = dict(zip("OACDEHILMNSTUY", """111101101101111 010101111101101 111100100100111 110101101101110 111100110100111 101101111101101 111010010010111
100100100100111 101111111101101 111101101101101 111100111001111 111010010010010 101101101101111 101101010010010""".split()))


def _numbers(s):
    return np.float32([float(v) for v in s.split(",")]).reshape(-1, 2)


def _polygon(points, im):
    mask = np.zeros((im.height, im.width), np.uint8)
    cv2.fillPoly(mask, [np.int32(np.rint(points * 16))], 1, cv2.LINE_8, 4)
    return mask.astype(bool)


def _words(text, name, w, h, style):
    """The lines as large as they fit in w x h, stretched up to stretch= (default 1.35) to fill the width."""
    lines = text.split("|")
    for size in range(int(h * BIG), 8, -2):
        f = gfx.font(name, size)
        boxes = [f.getbbox(s) for s in lines]
        high = max(b[3] for b in boxes) - min(b[1] for b in boxes)
        wide = max(b[2] - b[0] for b in boxes)
        if high * len(lines) * 1.12 <= h * BIG and wide <= w * BIG:
            break
    out = Image.new("L", (wide, int(high * 1.12) * len(lines)))
    for n, (s, b) in enumerate(zip(lines, boxes)):
        ImageDraw.Draw(out).text(((wide - b[2] + b[0]) // 2 - b[0], int(high * 1.12) * n - min(b[1] for b in boxes)), s, font=f, fill=255)
    wide = min(w * BIG, wide * float(style.get("stretch", 1.35)))
    out = out.resize((int(wide), out.height))
    whole = Image.new("L", (int(w * BIG), int(h * BIG)))
    whole.paste(out, ((whole.width - out.width) // 2, (whole.height - out.height) // 2))
    return np.asarray(whole)


def sign(im, row):
    style = row["style"]
    quad = _numbers(style["quad"])
    where = _polygon(_numbers(style["wipe"]) if "wipe" in style else quad, im)
    px = np.array(im)
    light = px[..., :3].astype(int).max(2)
    where &= px[..., 3] > 0
    kept = _kept(px, style)
    where &= ~kept
    if "board" in style:
        px[where] = gfx.colour(style["board"])
    else:
        kind, _, n = style.get("ink", "any").partition(":")
        vivid = light - px[..., :3].astype(int).min(2)
        ink = where & {"dark": lambda: light < int(n), "light": lambda: light > int(n), "vivid": lambda: vivid > int(n),
                       "any": lambda: True}[kind]()
        ink = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & where
        # the kept frame is masked too, so its white does not bleed into the fill
        px[..., :3][ink] = cv2.inpaint(px[..., :3].copy(), (ink | kept).astype(np.uint8), 3, cv2.INPAINT_TELEA)[ink]
    size = lambda a, b: float(np.linalg.norm(quad[a] - quad[b]))  # noqa: E731
    w, h = max(size(0, 1), size(3, 2)), max(size(0, 3), size(1, 2))
    words = _words(row["text"], style.get("font", "sans-cond-b"), w, h, style)
    if style.get("turn") == "180":
        words = words[::-1, ::-1]
    if "bend" in style:
        rise, high = float(style["bend"]) * BIG, words.shape[0]
        x = np.arange(words.shape[1], dtype=np.float32)
        lift = rise * (1 - (2 * x / words.shape[1] - 1) ** 2)
        gx, gy = np.meshgrid(x, np.arange(int(high + rise), dtype=np.float32))
        words = cv2.remap(words, gx, gy - rise + lift[None, :], cv2.INTER_LINEAR, borderValue=0)
        quad = quad - np.float32([(0, float(style["bend"]))] * 2 + [(0, 0)] * 2)
    # drawn on a larger picture with a margin, so words may leave the frame
    edge = 64
    corners = np.float32([(0, 0), (words.shape[1], 0), (words.shape[1], words.shape[0]), (0, words.shape[0])])
    fine = 4
    warp = cv2.getPerspectiveTransform(corners, (quad + edge) * fine)
    ink = cv2.warpPerspective(words, warp, ((im.width + 2 * edge) * fine, (im.height + 2 * edge) * fine), flags=cv2.INTER_AREA)
    ink = cv2.resize(ink, (im.width + 2 * edge, im.height + 2 * edge), interpolation=cv2.INTER_AREA)[edge:-edge, edge:-edge]
    return _lay(px, ink / 255 * 1.25, style)


def _kept(px, style):
    return px[..., :3].min(2) > int(style.get("keep", 255))


def _lay(px, ink, style):
    ink = np.clip(ink, 0, 1) * float(style.get("flat", 1)) * (px[..., 3] > 0)
    ink = ink * ~_kept(px, style)
    px[..., :3] = px[..., :3] + (np.array(gfx.colour(style["fill"])[:3]) - px[..., :3]) * ink[..., None]
    return Image.fromarray(px, "RGBA")


def plate(im, row):
    """Words in 3x5 letters on a flat plate: box = the plate, board= its colour, frame= an edge colour, skew= pixels
    the right end sits lower. The rows are centred."""
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    lines = row["text"].split("|")
    skew = float(style.get("skew", 0))
    px, dy = im.load(), lambda i: round(skew * i / w)
    for i in range(w):
        for j in range(h):
            edge = "frame" in style and (i in (0, w - 1) or j in (0, h - 1))
            px[x + i, y + j + dy(i)] = gfx.colour(style["frame" if edge else "board"])
    top = y + (h - 6 * len(lines) + 1) // 2
    for n, s in enumerate(lines):
        at = (w - 4 * len(s) + 1) // 2
        for k, c in enumerate(s):
            for b, bit in enumerate(TINY[c]):
                if bit == "1":
                    i = at + 4 * k + b % 3
                    px[x + i, top + 6 * n + b // 3 + dy(i)] = gfx.colour(style["fill"])
    return im
