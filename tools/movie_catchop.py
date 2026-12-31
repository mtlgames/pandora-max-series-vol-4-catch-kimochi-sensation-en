"""The opening, CATCHOP.STR: the song's credits, its lyrics, and the name on Hinata's shirt. (The logo stays: D5.)

The Japanese is white with a black rim and never moves, so its letters are where a line's frames are always white, next to
where they are always black. They are filled in from around them and the English goes on top, as strong as they were.
"""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw

import movies

LETTERS = "ComicNeue-Bold.ttf"
# first and last frame, twice where the line is sung twice; the English
LYRICS = (([(193, 269)], "In the glittering breeze"),
          ([(270, 344)], "You sway before my eyes"),
          ([(347, 464)], "Why does my heart flutter so?"),
          ([(485, 611)], "I love those honest eyes of yours"),
          ([(612, 694)], "So keep them fixed on me"),
          ([(700, 760)], "Pretty please"),
          ([(765, 798), (1055, 1088)], "Catch! These dreams of mine"),
          ([(802, 834), (1090, 1122)], "Catch! are floating still"),
          ([(842, 906), (1123, 1191)], "Catch! My feelings waver, but"),
          ([(911, 943), (1192, 1232)], "Catch! just for you alone"),
          ([(947, 976), (1234, 1267)], "Catch! I'll open up, softly"),
          ([(977, 1054), (1268, 1352)], "Catch! Take hold of my pure heart"))
SONG = ((81, "Theme Song"), (114, "Catch! ~Hold Me, My Heart~"), (140, "Vocals: JINA"),
        (156, "Music and Arrangement: Atsushi Mikaki"), (172, "Lyrics: Nobuko Oike"))
SHIRT = range(954, 972)


def grown(mask, n):
    return cv2.dilate(mask.astype(np.uint8), np.ones((n, n), np.uint8))


class Text:
    """One text: spans of frames, rows (top, bottom) it stands in, English as [(x, y, anchor, size, words)]."""

    def __init__(self, film, spans, rows, english):
        self.spans, self.rows, (h, w) = spans, slice(*rows), (240, 320)
        self.film = film[:, :h * w].reshape(-1, h, w)
        inner = [i for a, b in spans for i in range(a + (b - a) // 5, b - (b - a) // 5)]
        there = self.film[inner, self.rows].astype(float)
        core, dark = np.quantile(there, 0.1, axis=0) > 180, np.quantile(there, 0.9, axis=0) < 120
        core, dark = core & (grown(dark, 5) > 0), dark & (grown(core, 5) > 0)
        self.core, self.dark = core, dark
        self.full = float(np.median([self.contrast(i) for i in inner]))
        self.old = np.zeros((h, w), np.uint8)
        self.old[self.rows] = grown(core, 5) | grown(dark, 5)
        self.horiz = rows == (68, 184)
        self.fill, self.rim = np.zeros((2, h, w))
        for x, y, anchor, size, words in english:
            for layer, stroke in ((self.fill, 0), (self.rim, 1.6)):
                im = Image.new("L", (w * 4, h * 4))  # four times the size, for smooth edges
                ImageDraw.Draw(im).text((x * 4, y * 4), words, font=movies.font(LETTERS, size * 4), fill=255, anchor=anchor,
                                        stroke_width=round(stroke * 4))
                if im.getbbox()[0] < 16 or im.getbbox()[2] > (w - 4) * 4:
                    raise ValueError(f"too wide: {words}")
                np.maximum(layer, np.asarray(im.resize((w, h), Image.BOX)) / 255, out=layer)

    def contrast(self, i):
        y = self.film[i, self.rows]
        return float(y[self.core].mean()) - float(y[self.dark].mean())

    def shows(self, i):
        return any(a <= i <= b for a, b in self.spans)

    def draw(self, movie, i, img):
        if not self.shows(i):
            return
        much = float(np.clip(self.contrast(i) / self.full, 0, 1))
        if much < 0.01:
            return
        if much > 0.8:  # what is behind the letters moves the measure a little
            much = 1
        for n, plane in enumerate(img):
            mask = self.old if n == 0 else grown(self.old.reshape(120, 2, 160, 2).max((1, 3)), 2)
            if self.horiz and n == 0:
                # Opening credits sit on a horizontally-striped wall: row-wise interpolation keeps every stripe crisp.
                xs = np.arange(plane.shape[1])
                for y in np.flatnonzero(mask.any(axis=1)):
                    m = mask[y] > 0
                    good = ~m
                    if good.any():
                        plane[y, m] = np.interp(xs[m], xs[good], plane[y, good])
            else:
                clean = cv2.inpaint(plane.clip(0, 255).astype(np.uint8), mask, 3,
                                    cv2.INPAINT_TELEA if n == 0 else cv2.INPAINT_NS)
                plane[mask > 0] = clean[mask > 0]
        movie.put(img, self.rim * much, (0, 0, 0))
        movie.put(img, self.fill * much, (255, 255, 255))


class Film(movies.Movie):
    name = "CATCHOP"
    trim_from = 24

    def __init__(self):
        super().__init__()
        self.texts = [Text(self.film, [(1, 74)], (68, 184), [(48, y, "lm", 14, words) for y, words in SONG])]
        self.texts += [Text(self.film, spans, (184, 214), [(160, 200, "mm", 16, words)]) for spans, words in LYRICS]
        name = Image.new("L", (400, 160))
        ImageDraw.Draw(name).text((200, 80), "IWASHIMIZU", font=movies.font("LiberationSansNarrow-Bold.ttf", 68), fill=255,
                                  anchor="mm")
        name = name.rotate(5, resample=Image.BICUBIC)
        self.shirt = np.asarray(name.resize((50, 20), Image.BOX)) / 255

    def wanted(self):
        return sorted({i for t in self.texts for a, b in t.spans for i in range(a, b + 1)} | set(SHIRT))

    @functools.cached_property
    def drops(self):
        """{frame: how much lower the shirt's letters are than in frame 962}."""
        y = self.film[:, :240 * 320].reshape(-1, 240, 320)
        letters, out = np.ascontiguousarray(y[962, 45:63, 191:233]), {}
        for i in SHIRT:
            r = cv2.matchTemplate(np.ascontiguousarray(y[i, 10:100, 191:233]), letters, cv2.TM_CCOEFF_NORMED)
            out[i] = int(r.argmax()) + 10 - 45
        return out

    def draw(self, i):
        img = self.frame(i)
        for t in self.texts:
            t.draw(self, i, img)
        if i in SHIRT:
            self.name_tag(img, 45 + self.drops[i])
        return img

    def name_tag(self, img, top):
        red = (img[2] > 145).repeat(2, 0).repeat(2, 1)  # the hair that passes in front
        spot = np.zeros((self.h, self.w), np.uint8)
        spot[top:top + 18, 193:232] = img[0][top:top + 18, 193:232] < 170
        spot = grown(spot, 3) * ~red
        clean = cv2.inpaint(img[0].clip(0, 255).astype(np.uint8), spot, 3, cv2.INPAINT_TELEA)
        img[0][spot > 0] = clean[spot > 0]
        ink = np.zeros((self.h, self.w))
        ink[top - 1:top + 19, 187:237] = self.shirt
        self.put(img, ink * ~red, (30, 30, 36))
