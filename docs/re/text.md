# Text engine, encoding, fonts, and text inventory

For insertion use the [phase 4 extraction inventory](extraction.md). It supersedes the preliminary counts and resolves the debug stubs, subcommand 0x0c and adjacent staging buffers.

See [the marker build](marker.md) for the selected English encoding and fourth font found in phase 5.

The initial survey used disassembly of `SLPS_027.12` (`0x8015f380..0x80166b0c`), decoding three font blocks
in `DATA00.DAT`, and scanning all 1,842 discovered scripts plus `SLPS_027.12`.

## Text engine (`op 0x30`, `0x8015f380..0x80166b0c`)
- **Single shared renderer:** all dialogue, menus, memory card messages, Data Convert prompts, quiz minigames, and Omake
  text draw through VM opcode `0x30` (`0x80161c44`).
- **No BIOS font calls:** zero `Krom2RawAdd` (`B0:51`/`B0:53`) stubs exist in `SLPS_027.12` (**verified** by full BIOS
  stub scan).
- **Native proportional VWF is ALREADY built into the engine** (**verified** at `0x801651f0..0x8016520c`):
  - Each glyph stores its own 4-bit width (`1..15` px) and 4-bit height (`15` px) in a 2-byte header.
  - After placing a glyph sprite, `cursor_x` (`0x1094($win)`) advances by `glyph.width + char_spacing` (`0x10a0($win)`,
    initialized to `1` px at `0x8015f3e8`, adjustable via `^PCnnn`).
  - Line height (`0x1096($win)` advance) is `font_height (15) + line_spacing` (`0x10a1($win)`, default `2` px -> `17` px
    pitch, adjustable via `^PLnnn`).
  - Auto-wrap (`0x80164798..0x8016483c`): if `cursor_x > box_x + box_w` and flag bit 13 (`^O`) is clear, resets
    `cursor_x = box_x` and advances `cursor_y`. Note: byte-wise auto-wrap has no English word-wrap logic, so English
    text MUST be pre-wrapped with `^m` in the build.
  - Text is horizontal left-to-right. Glyphs are unpacked on demand into a 4bpp VRAM cache (`0x380`/`0x3c0` VRAM X,
    16×16 tiles) and drawn as individual GPU sprites.

## Character encoding (**verified** via `0x801631dc`, `0x801645b0`, `0x8015f718`, `0x80186ff0`)
- **2-byte step:** the string cursor `0x1040($win)` is always multiplied by 2 (`sll $a0, $v1, 1`), so **every character
  and every control code consumes an even number of bytes** until `0x00` terminator.
- **Standard Shift-JIS** (39 lead bytes listed at `0x80186ff0`: `0x81..0x84`, `0x88..0x9f`, `0xe0..0xea`; trail bytes
  `0x40..0xfe`, stride 191).
  - **Special glyph override:** standard SJIS `0x8197` (`＠`) is drawn as a **heart icon (`♥`)** (14×15) in the font!
- **Custom 2-byte codes** (looked up in the 64-entry custom table at `0x801c68a8` when `lead_idx == 0xff`):
  - `0x876a`: `!?` (13×15)
  - `0x876b` (CP932 `㌣`): `!!` (12×15)
  - `0x8755`: `Ⅱ` (10×15)
  - `0x4c31` (`L1`): PlayStation `L1` button icon (13×15)
  - `0x5231` (`R1`): PlayStation `R1` button icon (15×15)
  - `0x2a2a` (`**`): square icon/symbol (15×15)
  - `0x2d2d` (`--`): slanted `!`/`?` symbol (9×15)
  - `0xfbfc` (`髙`), `0xfab1` (`﨑`), `0xfdfd` (15×15 symbol), plus blank placeholders `0xd100`, `0xdd00`, `0xdddd`, `0xa101`.
- **Phase 5 English VWF options:**
  1. **Zero-ASM option (2-byte proportional SJIS):** `Ａ..Ｚ` (`0x8260..0x8279`), `ａ..ｚ` (`0x8281..0x829a`), `０..９`
     (`0x824f..0x8258`), and some punctuation are present in the three proportional fonts. The fourth font has
     fixed-pitch letters for name entry. Font edits alone leave a separate issue with fixed-size
     player name slots (`8` bytes = 4 fullwidth chars at `0x801b4c20`/`0x801b4c29`), which would need either a 1-byte
     ASCII hook or wider name buffers.
  2. **1-byte ASCII hook (preferred to evaluate in Phase 5):** patching `0x801631dc`/`0x801645b0` to advance by 1 byte
     for `0x20..0x7e` (while keeping `^` control codes and 2-byte custom codes) halves English string byte length AND
     lets the 8-byte protagonist name slots hold 8 English letters natively without moving `0x801b4c20`!

## Control codes (`^` prefix, jump table `0x801408ec` — all 20 **verified** from disassembly)
Triggered when `byte[cursor*2] == 0x5e ('^')`; dispatched on `byte[cursor*2 + 1] - 0x41` (`'A'..'w'`).

| Code | Byte len | Disasm addr | Effect | Script uses |
|---|---:|---|---|---:|
| `^Axx` | 4 | `0x80163dac` | Print decimal integer from arg slot `hex(xx)` (`0x1048[xx]`) | 0 |
| `^B` / `^b` | 2 | `0x801632fc` / `0x80163320` | Enable / disable dim/alternate tint `(0x76, 0x45, ...)` (flag bit 12) | 68 / 68 |
| `^Crrggbb` | 8 | `0x80163984` | Set RGB text color (`0x2c..0x2e` = hex `rr`, `gg`, `bb`) | 9,189 |
| `^e` | 2 | `0x80163344` | End text command immediately (advance script PC +1) | 0 |
| `^Fxx` | 4 | `0x80163cf8` | Switch active font slot (`0x10a3($win) = hex(xx)`) | 0 |
| `^L` | 2 | `0x80163c94` | Wait for button press, then clear page (flag bits 8 & 4) | 8,952 |
| `^l` | 2 | `0x80163b50` | Clear page immediately and reset cursor to `(box_x, box_y)` | 1,434 |
| `^M` | 2 | `0x801633c4` | Wait for button press, then newline (flag bits 4 & 9) | 3,033 |
| `^m` | 2 | `0x8016336c` | Newline immediately (`cursor_x = box_x`, `cursor_y += 15 + line_sp`) | 17,208 |
| `^Nxx` | 4 | `0x80163ff4` | Insert player name: `00` = family (`0x801b4c20`, 8 B + NUL), `01` = given (`0x801b4c29`, 8 B + NUL) | 930 |
| `^O` / `^o` | 2 | `0x801632b4` / `0x801632d8` | Disable / enable auto line-wrap (flag bit 13) | 0 |
| `^PCnnn` / `^PLnnn` | 6 | `0x80164110` | Set char spacing (`'C'`, `0x10a0`) or line spacing (else, `0x10a1`) to decimal `nnn` | 14 |
| `^S` | 2 | `0x80163940` | Wait / sync / pause-skip flag | 858 |
| `^sBBCCPP` | 8 | `0x801636ec` | Play sound effect via `SsUtKeyOn` (`0x8017aee8`) | 0 |
| `^Txx` | 4 | `0x80163f18` | Insert dynamic string from arg slot `hex(xx)` (`0x1048[xx]`) | 2 |
| `^V` | 2 | `0x8016425c` | No-op | 0 |
| `^Wxxxx` | 6 | `0x801634fc` | Set typing speed (`0x1098`; `fffe` = restore user option speed from `0x801b4c38`) | 74 |
| `^wxx` | 4 | `0x80163428` | Wait `hex(xx)` frames (flag bit 6) | 313 |

## Font binary format (**verified** via `0x80166850..0x80166938`, `0x8015fa04..0x8015fe68`)
All four font blocks in `DATA00.DAT` share one uncompressed format:
- `+0x0000 .. +0x0007`: 8-byte header (`u16 0x0065`, `u8 height = 0x0f`, `u8 0`, `u32 0`).
- `+0x0008 .. +0x746b` (`0x7464` bytes = `7,449` `u32` offsets = `39 × 191`): copied to `0x801b79e8 + slot * 0x7760`.
  Index = `lead_idx * 191 + (trail - 0x40)`. Value = byte offset into bitmap pool (`font + 0x75ec`), or `0xffffffff` if absent.
- `+0x746c .. +0x75eb` (`0x180` bytes): copied to `0x801c68a8` — `64 × u16` custom character codes (`0x746c..0x74eb`)
  followed by `64 × u32` bitmap pool offsets (`0x74ec..0x75eb`).
- `+0x75ec .. EOF`: glyph bitmap pool. Each glyph starts with `u16 hdr`:
  - `width = (hdr >> 4) & 0xf` (`1..15` px), `height = hdr & 0xf` (`15` px).
  - `row_bytes = (width + 3) // 4`.
  - Followed by `height * row_bytes` bytes of **2bpp MSB-first** pixel data (`0` = transparent, `1..3` = shade/outline/ink,
    expanded to 4bpp VRAM tiles via `0x8015fd50..0x8015fe68`).

### Font files on disc
| `DATA00.DAT` sector | Sectors | Size | Standard SJIS glyphs | Custom glyphs | Notes |
|---:|---:|---:|---:|---:|---|
| `12` | 117 | 239,616 B | 3,371 | 14 | Main font (loaded by boot script `0x80185470`) |
| `129` | 52 | 106,496 B | 1,245 | 9 | Secondary / smaller font |
| `30476` | 117 | 239,616 B | 3,371 | 13 | Alternate style / bold font |
| `55735` | 118 | 241,664 B | 3,371 | 13 | Name entry. All 62 Latin alphanumerics have a 15 px advance before spacing. |

## String pointers and staging buffers (**verified** via `0x801623f0` and `0x80165f6c`)
Inside scripts, text strings are NUL-terminated, 4-byte aligned (padded with `0x00` + remaining pad count `0x01`/`0x02`/`0x03`),
and referenced in three ways:
1. **`op 0x30 sub 0x0b` direct (`b2 == 0`)** (`0x8016254c`): `word[1]` = `u32` byte offset of string within script
   (2,740 refs across 1,842 scripts; includes memory card messages, menus, names, and blank staging buffers).
2. **`op 0x30 sub 0x0b` indirect (`b2 != 0`)** (`0x80162450`): `word[1]` = `u32` offset to a `u32[]` table of string
   offsets, indexed by `b3` (or local variable `b3 & 0x7f` if `b3 & 0x80` is set) (6,940 refs across 1,842 scripts).
3. **`op 0x30 sub 0x17` (`strcat` to staging buffer)** (`0x80165f6c`): copies string at `script_base + word[2]` into
   `script_base + word[1] + var[b2 & 0x7f]` and advances `var[b2 & 0x7f]` by `strlen(src)` (**28,921 refs** — the main
   dialogue assembly mechanism!).
   - **CRITICAL FOR PHASE 4/5/7:** `word[1]` points to a pre-allocated space-filled staging buffer (`　　　...` or
     `^l　　　...`) inside the script! When translating, the script rebuilder MUST enlarge those staging buffers (or check
     maximum appended English byte length) so `op 0x30 sub 0x17` never overflows into adjacent script data!

## Complete text source inventory (**verified**)
1. **`DATA00.DAT` scripts** (997 of 1,842 reachable scripts contain JP text):
   - **25,216 unique JP strings** (~735,832 unique JP bytes) via `op 0x30 sub 0x0b` (direct + indirect) and `sub 0x17`.
   - Includes main visual-novel scenarios (`sec 55716`'s 1,208-scene table), 28 chibi drama events (`sec 54665..55685`),
     Memory Card UI (`sec 25712`, incl. 16-byte save title `ぱんどらぼっくす` at `+0xe30`), Data Convert messages,
     Name Entry, trivia/quiz minigames (`sec 38967`, `39005`, etc.), and Omake modes (`sec 59758`).
   - Also check `op 0x30 sub 0x0c` (1 ref) and any other string-bearing opcodes during Phase 4's exhaustive coverage test.
   - Note: many scripts carry an unused compiler debug stub `'hako open error'` / `'hakoを多重に開かないでね'`; verify
     whether reachable before translating.
2. **`SLPS_027.12` (Main EXE)** (**verified** via `jp_left.py --sjis --kanji-runs --min 2`):
   - **Only 2 pairs of Japanese strings exist in the entire EXE** — both are default protagonist name (`里見` / `英彦`,
     padded with fullwidth spaces to 8 bytes + NUL):
     - `0x801409e4` (`file 0x11e4`): `里見　　` / `0x801409f0` (`file 0x11f0`): `英彦　　`
     - `0x80186cbc` (`file 0x474bc`, inside boot script): `里見　　` / `0x80186cc8` (`file 0x474c8`): `英彦　　`
   - All other `jp_left.py` hits in `SLPS_027.12` (`0x8018ec00..0x8018f2e0`, etc.) are verified binary tables (SPU pitch
     envelope tables / MIPS code).

## Phase 2 debug-tool leads
- **Master scene warp:** `sec 55716` holds a single 1,208-entry table of all story scripts and a 28-entry table of all
  chibi events; `boot` (`0x80185470`) dispatches Title (`65111`), Main Game (`55716`), Load (`25712`), Omake (`59758`),
  Options (`38872`), Credits (`59281`), and *Gochachiru* Trailer (`58784`) via `var[0x13]`. A Lua hook patching the
  loaded `DataRef` or `var[0x13]` / scene index variable gives instant cold-boot warps to every scene, menu, minigame,
  and ending.
- **Leftover mini-chara menu:** `sec 62390` contains an unreferenced `ミニキャラ劇　メニュー` (`La6201`, `La6202`, ...).
