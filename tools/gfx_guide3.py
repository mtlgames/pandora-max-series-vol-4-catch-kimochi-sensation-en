"""Vol. 3 guide. The info-menu script (DATA00 sector 5234) shows its text as sprites cut from the pack's images, a
screen element often spread over several of them and some regions shown twice. So the English is lettered on the
screen element (the "object") and every sprite's source rectangle is cut back out of it."""
import struct
from functools import lru_cache

from PIL import Image, ImageDraw

import gfx

SCRIPT, TABLE = 5234 * 2048, 1904  # the sprite records end where the packs' DataRefs begin


def _s16(v):
    return v - 65536 if v & 0x8000 else v


@lru_cache(None)
def records():
    start, end = SCRIPT - 60000, SCRIPT + TABLE
    w = struct.unpack_from(f"<{(end - start) // 4}I", gfx.data(), start)
    out = []
    for i in range(3, len(w) - 2):
        if w[i] == 0x808080 and w[i - 1] == 0:
            pos, size, tp, uv = w[i - 3], w[i - 2], w[i + 1] & 0xffff, w[i + 2]
            out.append((_s16(pos & 0xffff), _s16(pos >> 16), size & 0xffff, size >> 16, tp, uv & 255, uv >> 8 & 255))
    return out


def _hits(record, pack):
    """(img, x, y, w, h, dx, dy): the piece region a sprite shows, and where inside the sprite."""
    _, _, w, h, tp, u, v = record
    depth = 8 if tp >> 7 & 3 else 4
    per = 16 // depth
    u0, v0 = (tp & 15) * 64 * per + u, (tp >> 4 & 1) * 256 + v
    for k in gfx.images():
        if not k.startswith(f"{pack}_"):
            continue
        t = gfx.tim(k)
        if t.bpp != depth:
            continue
        tx, ty = t.vx * per, t.vy
        a, b, c, d = max(u0, tx), max(v0, ty), min(u0 + w, tx + t.w), min(v0 + h, ty + t.h)
        if c - a > 1 and d - b > 1:  # one-pixel slivers of a neighbour are left alone
            yield k, a - tx, b - ty, c - a, d - b, a - u0, b - v0


# ---- the English: object -> lines (y of the Japanese line, x, text[, align]) ----

def L(x, *pairs):
    """Lines sharing a left edge: y, text, y, text ..."""
    return [(pairs[i], x, pairs[i + 1], "l") for i in range(0, len(pairs), 2)]


def R(x, y, text, *fit):
    """A line ending at x; fit = a smaller size and the widest it may be, for a name in a narrow sprite."""
    return [(y, x, text, "r", *fit)]


def C(text, y=0):
    """A heading centred on its sprite."""
    return [(y, None, text, "c")]


OBJECTS = {
    62644: {
        "368": C("Girl Events Guide"),
        "369": C("Combo Combinations"),
        "370-371": R(33, 1, "Key") + L(36, 1, "Item Locations"),
        "372": C("Weapon Synthesis System", 1),
        "376": C("Back"),
        "377": L(5, 7, "Open every treasure chest lying in a dungeon",
                 25, "and a girl appears, a different one for each.",
                 43, "Here are their names, dungeon by dungeon, so",
                 61, "if there's one you haven't met yet, go and",
                 79, "look for her.",
                 98, "Have events with all of the girls, and a",
                 115, "mysterious enemy, the 'White Knight',",
                 133, "will appear."),
        "378-389": L(11, 6, "Cave of Delusion", 24, "Forest of Carase", 42, "Pass of Kanwoo", 61, "Cursed Waterway",
                     78, "Mt. Blama", 97, "Overhanging Cliff", 114, "Viktor's Villa", 132, "Viktor's Mansion",
                     150, "Mansion (special conditions)")
        + L(172, 6, "Lilith", 24, "Tiara", 42, "Popi", 61, "Kika", 78, "Moamoa", 97, "Mistina", 114, "Drunk Lady",
            132, "Ariel")
        + L(186, 150, "???"),
        "390-391": L(5, 3, "Combos are special skills and spells that come",
                     21, "from certain combinations of skills.",
                     39, "Here we reveal those combinations, so if you",
                     57, "haven't seen the more spectacular combos yet,",
                     75, "be sure to take a look!"),
        # "Key Items can be" of line 1 (x=7..95) is line 3's (x=69..157), shown a second time 62 px right
        "392-397": L(7, 27, "Key Items can be") + L(99, 27, "found all over")
        + L(7, 47, "the world in various ways.")
        + L(7, 64, "Find where") + L(69, 64, "Key Items can be") + L(161, 64, "found")
        + L(7, 83, "by checking their names here."),
        "398": L(15, 11, "After clearing Tarta's royal palace events,",
                 29, "visit the palace again, and you'll be able",
                 46, "to synthesize weapons. Synthesis is a",
                 65, "complex system, with weapons combined",
                 82, "in order of priority, so use the 5 rules",
                 100, "introduced here as a guide, and try your",
                 118, "hand at making the strongest weapon",
                 136, "of all!"),
        "401": C("○ Button: Next", 3),
        "402": C("× Button: Back", 2),
    },
    62716: {
        "405": C("Blue Pendant"), "406": C("Maiden's Tear"), "407": C("Cavern Brooch"),
        "408": C("Thales's Wallet"), "409": C("Dragon Scale"), "410": C("Rosary"), "411": C("Two Dresses"),
        "412": C("Withered Rose"), "413": C("Mysterious Note"), "414": C("White Knight Card", 1),
        "415": C("Basic Synthesis"), "416": C("Same-Rank Synthesis"), "417": C("Fixed Synthesis"),
        "418": C("Special Rules"),
        "421": C("Same-Type Mix"),  # "Same-Type Synthesis" does not fit 64 px
    },
    62733: {
        "423-424": L(2, 0, "A beautiful blue stone pendant that Irisha", 17, "wore around her neck"),
        # the first 112 px of this line and of 452-457's are one texture
        "425-427": [(0, 3, "At the Forest of Carase,", "l", 12, 107)] + L(114, 0, "in a dragon's nest"),
        "428-429": L(1, 0, "A gem needed to unseal the Statue of the Maiden"),
        "430-431": L(2, 0, "Cursed Waterway chest"),
        "432-433": L(2, 0, "A lovely brooch showing a man and a woman", 17, "gazing at each other"),
        "434": [(0, 1, "Cave of Delusion", "l", 12, 79)],
        "435": L(2, 0, "The wallet Thales lost"),
        "436": L(3, 0, "Cave of Delusion pitfall"),
        "437-438": L(3, 1, "A big dragon scale that you were given by", 19, "Prill"),
        "439-440": L(3, 1, "Get it by taking on Prill's request in the", 19, "Forest of Carase."),
        "441-442": L(3, 1, "A cross pendant worn by a nun of the", 19, "Setima Abbey"),
        "443-447": L(3, 1, "Your reward for saving Sylphy, held captive", 18, "at the shoe shop in Setima"),
        "448-449": L(4, 1, "Women's casual clothes, stolen from a house at", 19, "great risk, for drag"),
        "452-457": [(2, 3, "At the Forest of Carase,", "l", 12, 107)] + L(114, 2, "in a house on")
        + L(16, 22, "the") + L(38, 22, "Pass of Kanwoo"),
        "458": L(3, 0, "Three sadly withered roses"),
        "459-460": L(2, 1, "At the choices after the escape game,", 19, "pick 'Climb the tree'"),
        "461-462": L(3, 0, "It reads: 'Memorize the horse's position, find",
                     17, "the room with a knight facing away in that spot,",
                     34, "and pull the lever. Fail and the guards come.'"),
        "463": L(2, 0, "Viktor's Mansion"),
        "464": L(7, 3, "A sign reading 'To ○○-san, White Knight'.", 21, "Not a very welcome thing..."),
        "465": L(6, 0, "Get it by beating the White Knight in battle"),
    },
    62770: {
        "466-473": L(4, 0, "Some weapons, mostly high-ranked ones, are",
                     17, "made by 'Fixed Synthesis'. In that case,",
                     34, "they're created unconditionally when you",
                     51, "mix certain pairs."),
        "474-480": L(3, 3, "Synthesizing weapons of the same rank (two",
                     22, "of the same weapon included) gives a weapon",
                     39, "of one of their types, one rank higher.")
        + L(4, 73, "Ex:") + L(33, 73, "Long Sword [Sword Rank 3] +")
        + L(35, 92, "Hand Axe [Scythe/Axe Rank 3] =", 110, "Buster Sword [Sword Rank 4]"),
        "481-494": L(3, 2, "Synthesizing weapons of the same type but",
                     19, "different ranks gives a weapon of that type",
                     37, "with the two ranks added.",
                     117, "same rank'.")
        + L(25, 80, "*") + L(8, 98, "uses")
        + L(36, 80, "Synthesis of the same type and rank", 98, "the rule for 'two weapons of the")
        # the three "Short Sword" lines are one texture, shifted differently each side of x 127: break them there
        + L(5, 156, "Ex:") + L(34, 156, "Short Sword") + L(130, 156, "[Sword Rank 2]")
        + L(33, 174, "Broadsword", 193, "Buster Sword")
        + L(130, 174, "[Sword Rank 4]", 193, "[Sword Rank 6]")
        + L(35, 236, "Short Sword", 256, "Short Sword")
        + L(133, 236, "[Sword Rank 2]", 256, "[Sword Rank 2]")
        + L(35, 275, "Long Sword [Sword Rank 3]")
        + L(247, 156, "+") + L(243, 174, "=") + L(250, 236, "+") + L(248, 256, "="),
        "495-500": L(3, 3, "Synthesizing weapons differing in type and",
                     21, "rank creates 'a weapon of the lower-ranked",
                     40, "type with the higher rank'.")
        + L(4, 87, "Ex:") + L(33, 87, "Short Sword [Sword Rank 2] +")
        + L(34, 106, "Hand Axe [Scythe/Axe Rank 3] =") + L(35, 123, "Long Sword [Sword Rank 3]"),
        "501-502": L(4, 3, "When one of the 3 creation rules other than",
                     21, "Fixed Synthesis applies and no weapon fits,",
                     39, "the rank is lowered step by step until a",
                     57, "weapon does fit."),
    },
    62826: {
        "507": C("2-Way Combo"), "508": C("3-Way Combo"), "509": C("4-Way Combo", 1),
        # rec 513 (x=220..236, y=75) shares 62826_03 (5..21, 54..71) = (x=5..21, y=147): both read "to"!
        # Keep x=205..207 of 62826_03 blank so rec 505 (1 px left overread) never bleeds beside the Combo Skills bubble.
        "510-524": L(85, 3, "By changing equipment,", 21, "the party can unleash all",
                     39, "sorts of attacks. When all", 57, "of certain skills are",
                     75, "usable in the party, ready") + L(223, 75, "to")
        + L(8, 93, "join forces based on the",
            111, "combination, a special combo fires.",
            129, "To use a special combo, you have",
            147, "to spend enough combo points for",
            165, "each of its skills."),
        "525-529": L(96, 3, "The magic attacks each", 21, "member can use go from",
                     39, "Lv1 to Lv3. Once the", 57, "whole party can cast",
                     75, "all of Lv1 to Lv3, you")
        + L(5, 96, "can unleash great magic: Lv4 combo magic.",
            112, "Like combo attacks, though, it",
            130, "takes a certain number of combo points,",
            147, "and if the points you've saved up aren't",
            164, "enough, the great magic won't go off."),
        "530-534": L(2, 1, "Flower Moon: swordsman's secret art")
        + L(17, 18, "Fang + Second Star", 35, "Misty Moon + Death Flicker", 52, "Misty Moon + Buster Down",
            69, "Air Strike + Fang")
        + L(2, 86, "Meteor: countless light bullets hit all foes")
        + L(17, 103, "Hard Shot + Triple Stab", 120, "Air Strike + Heat Slash", 137, "Lucifer + Strait Crossing",
            154, "Fang + Stormy Departure"),
        # shared textures: line 82 is line 344 four pixels on, 139 is 363, 99 is 269, and 122's last "+" is 363's
        "535-562": L(2, 2, "Giant Washtub: a huge washtub falls and") + R(248, 21, "crushes all foes")
        + L(21, 45, "Guard Break + Hard Shot +") + R(262, 62, "Lucifer")
        + L(19, 82, "Buster Down + Hard Shot") + L(208, 82, "+") + R(265, 99, "Stormy Departure", 11, 73)
        + L(21, 123, "Fang + Death Flicker") + R(265, 139, "Strait Crossing", 11, 61)
        + L(21, 163, "Dragon Roar + War Cry +") + R(262, 180, "Guard Break")
        + L(2, 211, "Hell: destroys everything inside its") + R(266, 228, "magic circle")
        + L(21, 250, "Death Flicker + Ghost Ship +") + R(265, 269, "Stormy Departure", 11, 73)
        + L(21, 296, "Edge Stab + Heat Slash") + R(264, 317, "+ Genocide")
        + L(15, 344, "Buster Down + Hard Shot") + L(189, 363, "+") + R(264, 363, "Strait Crossing", 11, 61),
        "563-581": L(7, 2, "Intense: a phantom art that calls 2 dragons")
        + L(25, 36, "Dragon Roar + Sea Dragon +") + L(77, 53, "Buster Down +") + R(264, 71, "Edge Stab")
        + L(25, 108, "Fang + Ghost Ship + Genocide +") + R(268, 129, "War Cry", 11, 32)
        + L(25, 157, "Dragon Roar + Lucifer +") + R(264, 178, "Strait Crossing + Guard Break"),
        "582": C("Combo Skills"),
        "583": C("Combo Magic"),
        "584-593": L(10, 0, "Explosion", 54, "Raging Gaia", 102, "Anger", 153, "Death Breath")
        # line 37's "Giant" is the first letters of 535-562's "Giant Washtub"; line 75 repeats x 145..161 at x 21
        + L(40, 17, "Fire combo magic (Fire Level 4)", 36, "Heat energy:",
            75, "Earth combo magic", 119, "Water combo magic (Water Level 4)",
            136, "Every kind of water disaster strikes", 170, "Wind combo magic (Wind Level 4)",
            187, "The Reaper's breath hits all enemies")
        + L(132, 36, "Giant blast!") + L(165, 75, "(Level 4)"),
    },
}
VERTICAL = {"582", "583"}
# regions no sprite shows, lettered straight onto the image: img -> (x, y, text, align)
EXTRA = {
    "62644_05": [(46, 1, "Rare", "r")],
    "62826_30": [(40, 90, "The ground opens into another world", "l")],
    # text no sprite record shows: lettered too, in case the game draws it some other way
    "62733_17": [(3, -1, "beat the slime", "l")],
    "62733_18": [(3, 17, "in battle", "l")],
    "62770_17": [(12, 2, "Dagger [Dagger Rank 2] +", "l"), (12, 20, "Dagger [Dagger Rank 2] =", "l"),
                 (12, 37, "Dagger [Dagger Rank 2]", "l")],
}


def _letter(mask, y, x, text, align, width, size=13, widest=None):
    """One line of 1-bit letters; a heading too wide for its sprite is condensed."""
    f = gfx.font("sans-cond-b", size)
    if align == "c":  # a heading on a narrow sprite: a smaller size before condensing
        f = next((s for n in (13, 12, 11) if (s := gfx.font("sans-cond-b", n)).getlength(text) <= width - 3),
                 gfx.font("sans-cond-b", 11))
    left, _, right, _ = f.getbbox(text)
    ink = Image.new("L", (right - left + 2, 18), 0)
    d = ImageDraw.Draw(ink)
    d.fontmode = "1"
    d.text((1 - left, 12), text, font=f, fill=255, anchor="ls")
    ink = ink.crop((1, 0, ink.width - 1, 18))
    if widest and ink.width > widest:
        ink = ink.resize((widest, 18), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
    if align == "c":
        if ink.width > width - 3:
            ink = ink.resize((width - 3, 18), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
        x = (width - ink.width) // 2
    elif align == "r":
        x -= ink.width
    if x < 0 or x + ink.width > width:
        raise ValueError(f"{text!r}: {x}..{x + ink.width} outside {width} px")
    mask.paste(255, (x, y + 1), ink)


def _classes(mask):
    """1 = outer edge, 2 = outline, 3 = letter, as the Japanese is layered."""
    out = Image.new("L", mask.size, 0)
    near = gfx.grow(mask, 1)
    out.paste(1, (0, 0), gfx.grow(near, 1))
    out.paste(2, (0, 0), near)
    out.paste(3, (0, 0), mask)
    return out


@lru_cache(None)
def layout(pack):
    """(img -> class image, notes) for one pack."""
    pieces, written, notes = {}, {}, []
    for name, lines in OBJECTS[pack].items():
        a, _, b = name.partition("-")
        rs = records()[int(a):int(b or a) + 1]
        x0, y0 = min(r[0] for r in rs), min(r[1] for r in rs)
        size = (max(r[0] + r[2] for r in rs) - x0, max(r[1] + r[3] for r in rs) - y0)
        if name in VERTICAL:
            flat = Image.new("L", (size[1], 18), 0)
            _letter(flat, 0, None, lines[0][2], "c", size[1])
            mask = Image.new("L", size, 0)
            mask.paste(flat.transpose(Image.ROTATE_270), ((size[0] - 18) // 2, 0))
            canvas = mask.point(lambda v: 3 if v else 0)
        else:
            mask = Image.new("L", size, 0)
            for y, x, text, align, *fit in lines:
                _letter(mask, y, x, text, align, size[0], *fit)
            canvas = _classes(mask)
        shown = Image.new("L", size, 0)
        clash = 0
        for r in rs:
            for k, sx, sy, sw, sh, dx, dy in _hits(r, pack):
                cx, cy = r[0] - x0 + dx, r[1] - y0 + dy
                if k not in pieces or name in VERTICAL:
                    t = gfx.tim(k)
                    pieces[k], written[k] = Image.new("L", (t.w, t.h), 0), Image.new("L", (t.w, t.h), 0)
                part = canvas.crop((cx, cy, cx + sw, cy + sh))
                shown.paste(255, (cx, cy, cx + sw, cy + sh))
                out, done = pieces[k].load(), written[k].load()
                src = part.load()
                for j in range(sh):
                    for i in range(sw):
                        if not done[sx + i, sy + j]:
                            out[sx + i, sy + j], done[sx + i, sy + j] = src[i, j], 1
                        elif (out[sx + i, sy + j] == 3) != (src[i, j] == 3):
                            clash += 1
        lost = sum(1 for m, s in zip(mask.getdata(), shown.getdata()) if m and not s)
        if clash or lost:
            notes.append(f"{pack} {name}: {clash} px differ from a shared texture, {lost} px of letters not shown")
    for k, lines in EXTRA.items():
        if k.startswith(f"{pack}_"):
            t = gfx.tim(k)
            mask = Image.new("L", (t.w, t.h), 0)
            for x, y, text, align in lines:
                _letter(mask, y, x, text, align, t.w)
            extra = _classes(mask)
            pieces.setdefault(k, Image.new("L", (t.w, t.h), 0)).paste(extra, (0, 0), extra.point(lambda v: 255 if v else 0))
    return pieces, notes


def inks(img):
    """(letter, outline, edge) palette indices of the Japanese in this image."""
    t = gfx.tim(img)
    px = t.pixels()
    edge, inner = [0] * 16, [0] * 16
    for y in range(t.h):
        for x in range(t.w):
            i = px[y * t.w + x]
            if i:
                out = any(0 <= a < t.w and 0 <= b < t.h and not px[b * t.w + a]
                          for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
                (edge if out else inner)[i] += 1
    letter = max((1, 3, 4, 5), key=lambda i: inner[i])
    outline = max((10, 14, 15), key=lambda i: inner[i])
    return letter, outline, max(range(1, 16), key=lambda i: edge[i])


def cut(im, row):
    """The image's share of every screen element of its pack, in the image's own letter colours."""
    img = row["img"]
    pieces, _ = layout(int(img.split("_")[0]))
    letter, outline, edge = inks(img)
    pal = [gfx.rgba(c) for c in gfx.palette(img, row["style"].get("pal"))]
    colours = {3: pal[14]} if img in ("62826_08", "62826_12") else {1: pal[edge], 2: pal[outline], 3: pal[letter]}
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.putdata([colours.get(v, (0, 0, 0, 0)) for v in pieces[img].getdata()])
    return out


def logo(im, row):
    """The katakana name on the wooden title plate (two images, the second 76 px to the right)."""
    import cv2
    import numpy as np
    left, right = gfx.picture("62644_03"), gfx.picture("62644_04", "62644_03")
    whole = Image.new("RGBA", (156, 60))
    whole.paste(right, (76, 0))
    whole.paste(left, (0, 0), left)
    a = np.array(whole)
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    wood = (r > 100) & (r > g) & (g > b + 15) & (r - b > 50)
    ink = np.zeros(wood.shape, "uint8")
    ink[32:53, 16:142] = 255
    ink[wood] = 0
    ink = cv2.dilate(ink, np.ones((3, 3), "uint8"))
    ink[:31] = 0
    for span in (slice(20, 50), slice(82, 140)):  # the name's top row, either side of the jewel
        ink[30, span] = ~wood[30, span] * 255
    for y in range(30, 55):  # the plate's grain runs across: each row takes its own wood colour
        if ink[y].any() and wood[y].any():
            a[y, ink[y] > 0, :3] = np.median(a[y, wood[y], :3], axis=0)
    whole = Image.fromarray(a)
    mask = gfx.text_mask(["Rubbish Blazon"], "sans-b", 15, {"align": "l", "aa": "0"})
    mask = mask.crop(mask.getbbox())
    if mask.width > 120:
        mask = mask.resize((120, mask.height), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
    big = Image.new("L", whole.size, 0)
    big.paste(mask, (78 - mask.width // 2, 37))
    for colour, m in (("#101820", gfx.grow(big, 2)), ("#c5e6f6", big)):
        whole.paste(Image.new("RGBA", whole.size, gfx.colour(colour)), (0, 0), m)
    off = 0 if row["img"].endswith("03") else 76
    part = whole.crop((off, 0, off + im.width, im.height))
    part.putalpha(im.getchannel("A"))
    return part


def magic(im, row):
    """Brush lettering over the lined paper of the two combo cards; the paper's lines are kept."""
    text, colour = row["text"], row["style"]["fill"]
    px = im.load()
    # ink is the card's one strongly coloured thing above the figure: give each such pixel the paper left of it
    for y in range(2, 30):
        for x in range(2, 94):
            r, g, b, _ = px[x, y]
            if max(r, g, b) - min(r, g, b) > 40 and (r > g + 30 if colour == "#8b2918" else b > r + 20) \
                    or r + g + b < 360:
                px[x, y] = px[1, y]
    mask = gfx.text_mask([text], "hand", 19, {"align": "l", "aa": "0"})
    mask = mask.crop(mask.getbbox())
    if mask.width > 90:
        mask = mask.resize((90, mask.height), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
    im.paste(Image.new("RGBA", mask.size, gfx.colour(colour)), (48 - mask.width // 2, 7), mask)
    return im
