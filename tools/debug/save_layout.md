# Save file & PS1 Memory Card layout (`SLPS-02712`)

All offsets and formulas below are **verified** by disassembling `SLPS_027.12` (`op 0x2f` save/load at
`0x8015d080..0x8015e2a0`, serializers `0x8014de10`/`0x8014de90` and `0x80169bdc`/`0x80169c64`), and confirmed against
the real game-written Memory Card fixture `work/saves/base.mcd` (`BISLPS-02712CATCH_00`, captured via `save.py capture-base`).

## PS1 Memory Card container (`.mcd`, 131,072 bytes = 16 × 8,192-byte blocks)
- **Block 0 (`0x0000..0x1FFF`)**:
  - Frame 0 (`0x0000..0x007F`): `"MC"` magic, zero padding, byte `0x7F` = XOR of bytes `0x00..0x7E`.
  - Frames 1..15 (`0x0080..0x07FF`, 128 bytes each): directory entries for slots 1..15.
    - `+0x00` (`u32`): `0x00000051` (in-use single-block file) or `0x000000A0` (free)
    - `+0x04` (`u32`): file size (`0x00002000` = 8,192 bytes = 1 block)
    - `+0x08` (`u16`): next block (`0xFFFF` = end)
    - `+0x0A` (20 B): filename (`BISLPS-02712CATCH_00`..`BISLPS-02712CATCH_14`, NUL-padded)
    - `+0x7F` (`u8`): XOR checksum of bytes `+0x00..+0x7E`.
- **Save Block `slot` (`slot * 0x2000`, 8,192 bytes)**:
  - `+0x000 .. +0x07F` (128 B): PS1 Save Header (`"SC"`, icon flag `0x13` = 3 frames, block count `0x01`, 64-byte
    Shift-JIS title at `+0x04..+0x43`, 16-color icon CLUT at `+0x60..+0x7F`).
  - `+0x080 .. +0x1FF` (384 B): 3-frame 16×16 4bpp PS1 save icon.
  - **`+0x200 .. +0x203` (4 B): `u32` payload checksum** (`0x8015e158` / `0x8015e1c8`):
    - Unsigned 32-bit sum of all `0x140` (`320`) little-endian `u32` words from `+0x204` through `+0x703` (`sum & 0xFFFFFFFF`).
  - **`+0x204 .. +0x703` (`0x500` = 1,280 bytes): serialized game state payload** (4 contiguous RAM regions).
  - `+0x704 .. +0x1FFF`: `0xFF` unused padding.

## Serialized payload map (`block + 0x204 .. block + 0x703`)

| Block offset | Payload offset | Size | PS1 RAM address | Contents |
|---:|---:|---:|---:|---|
| `0x204..0x283` | `0x000..0x07F` | `0x80` (128 B) | `0x801a74a0..0x801a751f` | 64 × `int16` global variables `G[0..63]` (`op 0x0c` sub `3..5`; `G[3..11]` = heroine affection values, default `5`) |
| `0x284..0x2D3` | `0x080..0x0CF` | `0x50` (80 B) | `0x801b4f50..0x801b4f9f` | 20 × `u32` global bitmasks `F[0..19]` (`op 0x0c` sub `0..2`). **`F[16]` (`blk+0x2C4`, RAM `0x801b4f90`) bit `0x80` = active story-in-progress flag** (checked by `BOOT +0x0194`: if `0`, Loading starts New Game Data Convert; if `1`, Loading resumes `MAIN_HUB` at `slot 8/9/10`). `F[12]`/`F[14]` (`0x801b4f80`/`0x801b4f88`) = clear/ending flags (`op 0x31` sub `0x11..0x13`). |
| `0x2D4..0x3D3` | `0x0D0..0x1CF` | `0x100` (256 B) | `0x801a7320..0x801a741f` | Global story/item/event bitflags (`op 0x0c` sub `7..9`, 2,048 bits). |
| `0x3D4..0x703` | `0x1D0..0x4FF` | `0x330` (816 B) | `0x801b4c20..0x801b4f4f` | System & profile block (`op 0x31`): see breakdown below. |

### System & profile block (`block + 0x3D4`, RAM `0x801b4c20`)

| Block offset | Rel | Size | PS1 RAM | Field |
|---:|---:|---:|---:|---|
| `0x3D4` | `+0x000` | 9 B | `0x801b4c20` | Protagonist family name (8 B Shift-JIS + NUL; default `里見　　`) |
| `0x3DD` | `+0x009` | 9 B | `0x801b4c29` | Protagonist given name (8 B Shift-JIS + NUL; default `英彦　　`) |
| `0x3E6` | `+0x012` | `u8` | `0x801b4c32` | `op 0x31` slot 6 (default `0x02`) |
| `0x3E7` | `+0x013` | `u8` | `0x801b4c33` | `op 0x31` slot 7 (default `0x02`) |
| `0x3E8` | `+0x014` | `u16` | `0x801b4c34` | BGM volume (`0..0x7F`, default `0x7F`) |
| `0x3EA` | `+0x016` | `u16` | `0x801b4c36` | SE volume (`0..0x7F`, default `0x7F`) |
| `0x3EC` | `+0x018` | `u16` | `0x801b4c38` | Message speed (`0`=Slow, `1`=Normal, `2`=Fast, `0xFFFF`=Instant) |
| `0x3EE` | `+0x01A` | `u16` | `0x801b4c3a` | `op 0x31` slot 8: `MAIN_HUB` mode (`0`=story, `1`=map, `3`=chibi) |
| `0x3F0` | `+0x01C` | `u16` | `0x801b4c3c` | `op 0x31` slot 9: `MAIN_HUB` scene index (`0..1207` / map `0..4` / chibi `0..27`) |
| `0x3F2` | `+0x01E` | `u16` | `0x801b4c3e` | `op 0x31` slot 10: `MAIN_HUB` sub-index |
| `0x3F4` | `+0x020` | `u32` | `0x801b4c40` | Options bitflags (`0x07` = Voice ON \| Vibration ON \| Choice Color ON) |
| `0x3F8` | `+0x024` | `0x30C` B | `0x801b4c44` | Gallery / CG / Photo Studio / Ending unlock bitfields (`op 0x31` sub `0x1a`/`0x1b`) |
