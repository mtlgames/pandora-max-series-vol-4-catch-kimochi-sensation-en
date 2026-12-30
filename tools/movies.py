"""English text in the movies (.STR): only the 16x16 blocks a change touches are written again (see mdec.py).

    python -X utf8 tools/movies.py [NAME ..]                   draw them; result kept in work/movies/ until a source changes
    python -X utf8 tools/movies.py sheet NAME OUT.png F F ..   those frames of the original over the English

Each movie is in tools/movie_<name>.py (class Film): `wanted()` gives the frames it changes, `draw(i)` one frame's new
planes. Needs ffmpeg on PATH. From the Vol. 5 repo.
"""
import functools
import hashlib
import importlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mdec  # noqa: E402

TREE = ROOT / "work/disc/tree"
WORK = ROOT / "work/movies"


def planes(name, w, h):
    """Every frame of the original decoded: (frames, w*h*3/2) bytes, Y then Cb then Cr."""
    path = WORK / f"{name}.yuv"
    if not path.exists():
        from skill import SKILL
        WORK.mkdir(parents=True, exist_ok=True)
        raw, part = WORK / f"{name}.2352", WORK / f"{name}.part"
        subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(TREE / f"{name}.STR"), str(raw)],
                       check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "psxstr", "-i", str(raw), "-an", "-fps_mode", "passthrough",
                        "-pix_fmt", "yuvj420p", "-f", "rawvideo", str(part)], check=True)
        raw.unlink()
        part.replace(path)
    return np.memmap(path, np.uint8, "r").reshape(-1, w * h * 3 // 2)


@functools.cache
def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / name), size)


def ycc(rgb):
    return np.asarray(Image.new("RGB", (1, 1), rgb).convert("YCbCr"))[0, 0].astype(float)


class Movie:
    name, w, h = "", 320, 240
    trim_from = None  # see mdec.splice: for a movie whose frames have no room for its text

    def __init__(self):
        self.film = planes(self.name, self.w, self.h)

    def split(self, flat):
        n, c = self.w * self.h, self.w * self.h // 4
        return (np.array(flat[:n], float).reshape(self.h, self.w), np.array(flat[n:n + c], float).reshape(self.h // 2, -1),
                np.array(flat[n + c:], float).reshape(self.h // 2, -1))

    def frame(self, i):
        return self.split(self.film[i])

    def put(self, img, mask, rgb):
        """Lay a colour over the planes through a mask of 0..1."""
        small = mask.reshape(self.h // 2, 2, self.w // 2, 2).mean((1, 3))
        for plane, value, m in zip(img, ycc(rgb), (mask, small, small)):
            plane += (value - plane) * m

    def changed(self, i, img, least=10):
        """The macroblocks (stream order: down, then right) whose samples differ from the original's."""
        old = self.frame(i)
        out = {}
        for m in range((self.w // 16) * (self.h // 16)):
            x, y = m // (self.h // 16) * 16, m % (self.h // 16) * 16
            a = slice(y, y + 16), slice(x, x + 16)
            b = slice(y // 2, y // 2 + 8), slice(x // 2, x // 2 + 8)
            if max(np.abs(img[0][a] - old[0][a]).max(), np.abs(img[1][b] - old[1][b]).max(),
                   np.abs(img[2][b] - old[2][b]).max()) > least:
                out[m] = img[0][a], img[1][b], img[2][b]
        return out


def names():
    return sorted(p.stem[6:].upper() for p in (ROOT / "tools").glob("movie_*.py"))


def movie_of(name):
    return importlib.import_module(f"movie_{name.lower()}").Film()


# ---- all frames of a movie ----

_job = {}


def _start(name):
    _job["movie"] = movie_of(name)
    _job["data"] = (TREE / f"{name}.STR").read_bytes()
    _job["frames"] = list(mdec.frames(_job["data"]))


def one(i):
    """(frame, new frame bytes or None, how much detail was dropped)."""
    movie, data = _job["movie"], _job["data"]
    new = movie.changed(i, movie.draw(i))
    if not new:
        return i, None, 0
    old = b"".join(data[o + 32:o + 32 + mdec.PAYLOAD] for o in _job["frames"][i][1])
    return i, *mdec.splice(old, movie.w // 16 * (movie.h // 16), new, len(old), movie.trim_from)


def redraw(name, only=None):
    """The movie's new bytes, same size and sectors."""
    _start(name)
    todo = [i for i in _job["movie"].wanted() if only is None or i in only]
    data, frames, drops = bytearray(_job["data"]), _job["frames"], []
    with ProcessPoolExecutor(6, initializer=_start, initargs=(name,)) as pool:
        for i, raw, drop in pool.map(one, todo, chunksize=16):
            if raw is None:
                continue
            drops.append(drop)
            chunks = frames[i][1]
            raw = raw.ljust(len(chunks) * mdec.PAYLOAD, b"\0")
            used = max(n for n in range(4, len(raw) + 4, 4) if raw[n - 4:n] != b"\0\0\0\0") if raw[-4:] == b"\0\0\0\0" else len(raw)
            for n, o in enumerate(chunks):
                data[o + 12:o + 16] = used.to_bytes(4, "little")
                data[o + 20:o + 28] = raw[:8]  # the STR header repeats the frame's
                data[o + 32:o + 32 + mdec.PAYLOAD] = raw[n * mdec.PAYLOAD:(n + 1) * mdec.PAYLOAD]
    print(f"{name}: {len(drops)} frames, detail dropped (median, most) {int(np.median(drops))}, {max(drops)}", flush=True)
    return bytes(data)


def patches(which=None):
    """{disc file: bytes} of every movie here, kept until a source file changes."""
    out = {}
    for name in which or names():
        key = hashlib.sha1()
        for path in [Path(__file__), ROOT / "tools/mdec.py", ROOT / f"tools/movie_{name.lower()}.py",
                     *sorted(ROOT.glob("fonts/*.ttf"))]:
            key.update(path.read_bytes())
        kept, mark = WORK / f"en/{name}.STR", WORK / f"en/{name}.sha1"
        if not (kept.exists() and mark.exists() and mark.read_text() == key.hexdigest()):
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(redraw(name))
            mark.write_text(key.hexdigest())
        out[f"{name}.STR"] = kept.read_bytes()
    return out


def sheet(name, out, wanted):
    """Original over English (decoded again from the new stream), side by side."""
    movie = movie_of(name)
    data = redraw(name, set(wanted))
    tmp = WORK / f"sheet_{name}.STR"
    spots = list(mdec.frames(data))
    tmp.write_bytes(b"".join(data[o - 8:o - 8 + mdec.SECTOR] for i in wanted for o in spots[i][1]))
    from skill import SKILL
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(tmp), str(tmp) + ".raw"], check=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "psxstr", "-i", str(tmp) + ".raw", "-an", "-fps_mode", "passthrough",
                          "-pix_fmt", "yuvj420p", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    new = np.frombuffer(raw, np.uint8).reshape(-1, movie.w * movie.h * 3 // 2)
    im = Image.new("RGB", (len(wanted) * (movie.w + 4), movie.h * 2 + 4))
    for n, i in enumerate(wanted):
        im.paste(picture(movie, movie.film[i]), (n * (movie.w + 4), 0))
        im.paste(picture(movie, new[n]), (n * (movie.w + 4), movie.h + 4))
    im.save(out)


def picture(movie, flat):
    y, cb, cr = movie.split(flat)
    parts = [Image.fromarray(y.astype(np.uint8))] + [Image.fromarray(p.astype(np.uint8)).resize((movie.w, movie.h))
                                                      for p in (cb, cr)]
    return Image.merge("YCbCr", parts).convert("RGB")


def main(argv):
    if argv[:1] == ["sheet"]:
        return sheet(argv[1], argv[2], [int(a) for a in argv[3:]])
    patches(argv)


if __name__ == "__main__":
    import movies  # so that a movie_*.py module and this script share one Movie class
    movies.main(sys.argv[1:])
