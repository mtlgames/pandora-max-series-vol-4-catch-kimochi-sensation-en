"""The name-entry script (DATA00 sector 54644) for two names of eight letters, typed on the Latin page only.

The Japanese script gives each name four cells of 16 pixels and lists eight cursor places, one by one. Its cell buffers
already hold eight characters (6ab8 family, 6acc given). Here the cells are 8 pixels wide, the cursor counts to 15 and
finds its place in a table, and every key press sends the cells through the name slots (asm/names.asm), which turns the
page's wide letters into the narrow ones. `patch` checks each word it replaces.
"""
from struct import pack, pack_into

SECTOR = 54644
STATE, FAMILY, GIVEN = 0x1d20, 0x6ab8, 0x6acc
RETURN = "04020000"
CELLS_X = [0x14 + 8 * i for i in range(8)] + [0x64 + 8 * i for i in range(8)]  # the box's left edge, per cell
BOX = 0x9cdc  # sprite record of the red box: width and height at +10; the box is 17 of its 32 pixels


def words(block, at, old, new):
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    if bytes(block[at:at + len(old)]) != old:
        raise ValueError(f"name entry {at:#x}: {bytes(block[at:at + len(old)]).hex()} is not {old.hex()}")
    block[at:at + len(new)] = new


def ref(at):
    return pack("<I", at).hex()


def patch(data):
    """New bytes of the script; code offsets don't move, what is added goes to the end."""
    b = bytearray(data)
    state, family, given = ref(STATE), ref(FAMILY), ref(GIVEN)

    # Enter: cells 0-7 are the family name, 8-15 the given one; the last cell keeps the cursor
    for at in (0xa2c, 0xa3c, 0xbb8, 0xbc8):
        words(b, at, "00010400", "00010800")
    for at in (0x9b8, 0xb8c):
        words(b, at, "00000400", "00000800")
    words(b, 0xa54, "00010700", "00010f00")
    words(b, 0xa64, "00000700", "00000f00")
    # L1 and R1 go round
    for at in range(0xcc0, 0xd90, 4):
        if b[at:at + 4].hex() in ("00010700", "00000700"):
            b[at + 2] = 0x0f

    # after a key press: cells -> name slots -> cells
    start = len(b)
    b += bytes.fromhex("0714bc05" + state + "31010000" + family + given + "31010101" + family + "31010102" + given
                       + "0a010000" + "feffffff" + "02000100" + RETURN)
    words(b, 0xa68, "0714bc05" + state, "04000000" + ref(start))

    # the box over the current cell: its place from a table
    table = len(b)
    b += pack("<16H", *CELLS_X)
    words(b, 0x119c, "0601bf0000010000", "0713bbbf" + ref(table) + "070100ba" + "00000d00" + "1103bbba" + "04000000"
          + ref(0x121c))
    words(b, 0x1184, "1102000015000f00", "11020000" + pack("<2H", CELLS_X[0], 0x0d).hex())

    words(b, BOX + 0x10, "20002000", "13002000")  # and 10 pixels wide

    # Latin page from the start, no other: its number, its letters, and L2/R2 do nothing
    words(b, 0x6c, "07140002" + state, "07140202" + state)
    words(b, 0x14f4,"bc150000", "04160000")
    words(b, 0xd98, "0713bf02", RETURN)
    words(b, 0xde4, "0713bf02", RETURN)
    words(b, 0x13cc, "0800000074140000", "04000000" + ref(0x13dc))  # no Hiragana and Katakana tabs
    # its symbols, on the board and in the table the keys read: only what a name can use
    old, new = "、。．：　　？！＿〃々〆ー・／～…", "．－’！？　" + "　" * 11
    for at in (0x6cd0, 0x6f24):
        text = bytes(b[at:b.index(0, at)])
        raw = text.replace(b"^m", b"") if at == 0x6cd0 else text
        cut = old[:6].encode("cp932"), old[6:].encode("cp932")
        for a, z in zip(cut, (new[:6], new[6:])):
            if raw.count(a) != 1:
                raise ValueError(f"name entry {at:#x}: symbols not found")
            p = at + raw.index(a)
            b[p:p + len(a)] = z.encode("cp932")
    # SELECT (:Default) copies 0x0f50 / 0x0f5c via op 31 01 mode 0 (name_set): put English default names there
    words(b, 0x0f50, "97a28ca981408140", b"Satomi\x00\x00".hex())
    words(b, 0x0f5c, "8970954681408140", b"Hidehiko".hex())
    pack_into("<I", b, 0, len(b))
    return bytes(b)
