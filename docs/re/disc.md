# Disc, EXE, and memory map

All addresses are for `SLPS_027.12` (`rom.sha1`: `.bin` SHA-1 `5fd66572f631aa930fb55f387a33961d4ef376b8`).

## Prior work
- **verified** (web search across romhacking/translation sources, 2026-12-31): no earlier English, Korean, Chinese, or
  Spanish fan translation patch or public extraction tool exists for *Catch! Kimochi Sensation* (`SLPS-02712`).
- Unlike sibling Pandora Max Series Vol. 1–3 (`ROTENTRY.BIN` + `.GRP` archives + LZSS-compressed EXE at `0x80010000`),
  Vol. 4 uses a completely different engine: an uncompressed EXE at `0x80140000` and a single flat sector-addressed
  archive `DATA00.DAT` indexed directly by script bytecode.

## Disc layout
One Mode 2/2352 data track, ten files in the root.

- **verified** (`tests/test_identity.py`, `tests/test_build.py`): `dumpsxiso` + `mkpsxiso` 2.30 with no edits produces
  a byte-identical `.bin` (SHA-1 `5fd66572f631aa930fb55f387a33961d4ef376b8`).
- The dump's ISO directory dates `PANDORA.STR` `2018-05-25` (all other files `2000`) and its bytes from offset 21 differ
  from Vol. 1/2's copies. Dump size `578,142,768` bytes, CRC-32 `f9b433d8`, MD5 `fa33506479b4cc8ad09eb8a39520ce83`
  (not yet compared against Redump; noted in `docs/status.md`).

The EXE's file tables (`0x80186e14` and `0x80186e68`, initialized via `CdSearchFile` at `0x80141a1c`) reference seven
disc files (`\PANDORA.STR`, `\CATCHOP.STR`, `\DATA00.DAT`, `\XA00.XA`..`\XA03.XA`); `ZTRACK.DAT` is not referenced.

| File | Extracted size | Format / Role | Status |
|---|---|---|---|
| `SYSTEM.CNF` | 68 B | Boots `SLPS_027.12` | **verified** |
| `SLPS_027.12` | 327,680 B (`0x50000`) | Uncompressed PS-X EXE (load `0x80140000`, `t_size 0x4f800`, entry `0x801824e8`, `$gp 0x8018f6cc`, stack `0x801ffff0`) | **verified** (header + disassembly) |
| `DATA00.DAT` | 133,511,168 B (65,191 × 2048 B sectors) | All scripts, fonts, VRAM/TIM graphics, VAB/SEQ audio, and 3D/sprite assets (`docs/re/archives.md`) | **verified** (BFS walk + sector scan) |
| `PANDORA.STR` | 2,279,936 B (976 × 2336 B sectors) | Pandora Box Creative Office logo movie: 195 frames, 320×240, 854 video + 122 audio sectors (English only) | **verified** (STR header parse + emulator shots) |
| `CATCHOP.STR` | 34,199,040 B (14,640 × 2336 B sectors) | Opening movie: 1,464 frames, 320×240, 12,810 video + 1,830 audio sectors. Burnt-in song credits card, `Catch! 〜気持ちセンセーション〜` title logo, and Japanese lyric subtitles | **verified** (STR header parse + emulator shots) |
| `XA00.XA`..`XA03.XA` | 130,928,128 / 121,957,888 / 77,405,696 / 22,836,736 B (2336 B/sector) | Streamed voices and music | **verified** (EXE file table + 2336 B sector alignment) |
| `ZTRACK.DAT` | 27,648,000 B | End padding (0 non-`0xFF` bytes across entire file) | **verified** (full-file byte scan) |

## Boot timeline (**verified** via `emu.py` tours `work/recon/tour1..tour10`)
- Frames `0..~1000`: black / BIOS / init.
- Frames `~1050..1450`: `PANDORA.STR` (Pandora Box logo; `start` skips at ~1500).
- Frames `~1500..1650`: `CATCHOP.STR` opens with song credits card (`主題歌 / Catch! 〜抱きしめて, My Heart〜 / 歌:JINA / 作詞:大池 叙子 / 作曲・編曲:三垣 敦史`), followed by the opening movie with burnt-in Japanese lyric subtitles (`circle` skips after ~frame 2000).
- ~600 frames after skipping `CATCHOP.STR`: photo-collage title screen slides in with 4 buttons (`はじめから`, `つづきから` highlighted by default, `おまけ`, `オプション`). Input unlocks ~300 frames after the menu finishes sliding in (after the title voice call).

## PS1 RAM memory map (**verified** via disassembly of `0x801824e8` and `0x80141788`)

| RAM range | Size | Purpose |
|---|---|---|
| `0x80010000 .. 0x8013ffff` | `0x130000` (1,216 KB) | Main dynamic heap (`init_heap(0x80010000, 0x130000, 0x80)` at `0x80141794`) |
| `0x80140000 .. 0x8018546f` | `0x45470` (~277 KB) | Main EXE `.rodata` + `.text` (uncompressed; file offset `0x800 + (addr - 0x80140000)`) |
| `0x80185470 .. 0x80186e0d` | `0x199e` (6,558 B) | Embedded boot VM script (executed at startup via `0x8014e84c`, `$a0 = 0x80185470`) |
| `0x80186e0e .. 0x8018f747` | `0x893a` (~34 KB) | EXE `.data` / `.sdata` (`$gp = 0x8018f6cc`): file tables (`0x80186e14`, `0x80186e68`), VM opcode table (`0x80186e80`), SJIS lead table (`0x80186ff0`), sine/cos & SPU tables |
| `0x8018f748 .. 0x801ffcc7` | `0x70580` (~449 KB) | Main EXE `.bss` (zeroed at `0x801824e8..0x80182504`): VM script/asset/var slots (`0x801a71a8`, `0x801a7440`, `0x801a7520`), player name buffer (`0x801b4c20`), font index & VRAM cache tables (`0x801b79e8..0x801fxxxx`) |
| `0x801ffcc8 .. 0x801ffff0` | — | Stack (header sets `sp = 0x801ffff0`; startup writes `sp = 0x807ffff8`, aliasing to `0x801ffff8` on 2 MB PS1; `_stacksize = 0x8000`) |

### Free space candidates (for Phase 5+ code/data patches)
- **Disc space (verified):** `DATA00.DAT` sector offsets are 24-bit (`0..16,777,215` sectors) and `ZTRACK.DAT` alone is 27.6 MB of `0xFF` padding; growing `DATA00.DAT` (by appending resized scripts/fonts/VRAMs or repacking) has >100 MB of free CD space.
- **RAM space (candidates — verify with xrefs + write watch before using):**
  - If small asm hooks are needed (e.g. 1-byte ASCII text engine or name-slot widening), candidates are unused/stubbed debug code or shrinking the heap top (`0x80141798`: `lui $a1, 0x13` -> e.g. `0x12c000` with a 16 KB reserved block at `0x8013c000`, after verifying peak heap usage on the original disc) or extending `SLPS_027.12` only if BSS/heap stays clear. Because the engine already has native proportional VWF (`docs/re/text.md`), code hooks will be minimal or zero.
