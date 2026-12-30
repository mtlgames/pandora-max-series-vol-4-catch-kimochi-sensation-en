"""Two-byte English for Catch's native proportional sprite renderer."""
import struct
from functools import lru_cache

KEYBOARD = 55735
FONTS = ((12, 117), (129, 52), (30476, 117), (KEYBOARD, 118))
POOL = 0x75ec
MISSING = 0xffffffff

# Original five-bit scanlines, ASCII order. Descenders drop below the baseline.
SCANLINES = """
00000000000000 04040404040004 0a0a0a00000000 0a1f0a0a1f0a00
040f140e051e04 19190204081313 0c12140c15120d 04040400000000
02040808080402 08040202020408 00150e1f0e1500 0004041f040400
00000000000408 0000001f000000 00000000000004 01010204081010
0e11131519110e 040c040404040e 0e11010204081f 1e01010e01011e
02060a121f0202 1f10101e01011e 0608101e11110e 1f010204080808
0e11110e11110e 0e11110f01020c 00000400000400 00000400000408
02040810080402 00001f001f0000 08040201020408 0e110102040004
0e11171b17100e 0e11111f111111 1e11111e11111e 0f10101010100f
1e11111111111e 1f10101e10101f 1f10101e101010 0f10101711110f
1111111f111111 0e04040404040e 0702020202120c 11121418141211
1010101010101f 111b1515111111 11191513111111 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e
1f040404040404 1111111111110e 111111110a0a04 1111111515150a
11110a040a1111 11110a04040404 1f01020408101f 0e08080808080e
10100804020101 0e02020202020e 040a1100000000 0000000000001f
08040000000000 00000e010f110f 10101e1111111e 00000f1010100f
01010f1111110f 00000e111f100e 0304040e040404 00000f110f010e
10101e11111111 04000c0404040e 0200060202120c 10101214181412
0c040404040406 00001a15151515 00001e11111111 00000e1111110e
00001e111e1010 00000f110f0101 00001619101010 00000f100e011e
08081e08080906 0000111111110f 00001111110a04 0000111115150a
0000110a040a11 000011110f010e 00001f0204081f 02040408040402
04040404040404 08040402040408 00000815020000
"""
ART = SCANLINES.split()


def encode(text):
    """Plain text only. Keep VM commands outside this encoder, even for '^'."""
    if any(not 32 <= ord(c) <= 126 for c in text):
        raise ValueError(f"not printable ASCII: {text!r}")
    return b"".join(bytes((0x84, 0x9e + ord(c) - 32)) for c in text)


@lru_cache(None)
def glyph(c):
    rows = bytes.fromhex(ART[ord(c)-32])
    ink = {(x, y) for y, row in enumerate((0,1,1,2,2,3,4,4,5,6), 3)
           for x in range(5) if rows[row] & (16 >> x)}
    if c in "gjpqy":
        ink = {(x, y+2 if y >= 11 else y) for x, y in ink} | {
            (x,y+i) for x,y in ink if y == 11 for i in (0,1)}
    left = min((x for x, y in ink), default=0)
    width = max((x for x, y in ink), default=1) - left + 3
    edge = {(x+i, y+j) for x,y in ink for i in (-1,0,1) for j in (-1,0,1)}
    data = bytearray([width * 16 + 15, 0])
    for y in range(15):
        for x in range(left-1, left-1+width, 4):
            data.append(sum((1 if (x+i,y) in ink else 3 if (x+i,y) in edge else 0)
                            << (6 - 2*i) for i in range(4)))
    return bytes(data)


def advance(c):
    return (glyph(c)[0] >> 4) + 1


def width(text):
    return sum(map(advance, text))


def in_cell(data):
    """The same letter in the middle of 8 pixels, the width of a name-entry cell (tools/name_entry.py)."""
    w = data[0] >> 4
    out, left = bytearray([8 * 16 + 15, data[1]]), (8 - w) // 2
    for y in range(15):
        row = data[2 + y * ((w + 3) // 4):][:(w + 3) // 4]
        px = [0] * left + [row[x // 4] >> (6 - 2 * (x % 4)) & 3 for x in range(w)]
        px += [0] * (8 - len(px))
        out += bytes(sum(v << (6 - 2 * i) for i, v in enumerate(px[at:at + 4])) for at in (0, 4))
    return bytes(out)


def font(block, keyboard=False, cells=False):
    """Repack only the bitmap pool. Preserve all custom codes, aliases and non-Latin art.
    cells: the name editor's cells are 8 pixels wide."""
    out = bytearray(block)
    pool = bytearray()
    offsets = {}
    latin = {191 + ord(c) - (0x20 if c.islower() else 0x21): c for c in
             "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"}
    fixed = {c: idx for idx,c in latin.items()}
    for cell in [*range(8, 0x746c, 4), *range(0x74ec, POOL, 4)]:
        p, = struct.unpack_from("<I", block, cell)
        idx = (cell - 8) // 4
        n = idx - (3*191 + 0x9e - 0x40)
        if 0 <= n < 95:
            if p != MISSING:
                raise ValueError("English range occupied")
            c = chr(32+n)
            if keyboard and cells:
                data = in_cell(glyph(c))
            elif keyboard and c in fixed:
                # The name editor advances a fixed 16 pixels per letter.
                struct.pack_into("<I", out, cell, struct.unpack_from("<I",out,8+4*fixed[c])[0])
                continue
            else:
                data = glyph(c)
        elif idx in latin and not keyboard:
            data = glyph(latin[idx])
        elif p == MISSING:
            continue
        elif cells and keyboard and 21 * 191 <= idx < 0x746c // 4 - 2:
            struct.pack_into("<I", out, cell, MISSING)  # room for the cells' letters: rare kanji (9940 on), which only
            continue  # the Japanese name conversion shows
        else:
            start = POOL + p
            header = block[start]
            size = 2 + (header & 15) * (((header >> 4) + 3) // 4)
            data = bytes(block[start:start+size])
            if len(data) != size:
                raise ValueError("short glyph")
        if data not in offsets:
            offsets[data] = len(pool)
            pool.extend(data)
        struct.pack_into("<I", out, cell, offsets[data])
    if POOL + len(pool) > len(block):
        raise ValueError("font too big")
    out[POOL:POOL+len(pool)] = pool
    return out
