# Archives, compression, and script VM (`DATA00.DAT`)

All findings below are **verified** by disassembling `SLPS_027.12` (`0x801452a0`, `0x80145384`, `0x801495c0`, `0x8014e840`,
`0x8015be10`, `0x80166684`) and recursively parsing all 65,191 sectors of `DATA00.DAT`.

## Compression: none
- **verified** (disassembly of `0x801452a0`, `0x80145384`, `0x8015be10`, `0x8014d880..0x8014d930`, and full parse of all
  4,861 TIMs, four fonts, and 1,842 scripts): neither `SLPS_027.12` nor `DATA00.DAT` uses LZ or custom compression.
  - Scripts, fonts, `VRAM`/`.TIM` packs, `.VAB`, `.SEQ`, and 3D/sprite assets are all stored uncompressed at 2048-byte
    sector boundaries.
  - Only `PANDORA.STR` and `CATCHOP.STR` use standard PS1 MDEC video compression (and `XA00..03.XA` use ADPCM audio).

## `DATA00.DAT` addressing (no central index)
`DATA00.DAT` (133,511,168 bytes = 65,191 × 2048-byte sectors) has **no master directory header**. Every asset read goes
through `0x8015be10` (only 2 callers in the EXE: `0x801452a0` and `0x80145384`, which in turn have only 5 callers total:
four in VM opcode `0x09` at `0x801495c0` and one in VM opcode `0x30 sub 0xff` at `0x80166700`).

Each file reference is an 8-byte descriptor stored inside the caller script's data pool:
```c
struct DataRef {
    uint32_t archive_id; // 0 = DATA00.DAT (entry 0 of 0x80186e68); -1 = dev PC-host stub (no-op)
    uint32_t loc;        // bits 31..24 = sector_count (1..255); bits 23..0 = start_sector in DATA00.DAT
};
```
- `byte_size = (loc >> 24) << 11` (up to 255 sectors = 522,240 bytes per single load).
- `start_sector = loc & 0x00ffffff` (24-bit sector offset from start of `DATA00.DAT`).
- **Implication for builds:** growing a script, font, or `VRAM` pack past its original sector count is trivial — place
  the enlarged block at new sector(s) (or repack `DATA00.DAT` sequentially) and update every `DataRef` pointing to it
  (including both `start_sector` and `sector_count`). Watch the 255-sector (510 KB) per-block limit.

## Script VM architecture (**verified** via `0x8014e840..0x8014e988`)
- The VM executes an active linked list of script tasks (`head = *(u32*)0x8018f74c`). Each task struct has:
  - `+0x02` (`u8`): variable bank / task slot id (indexes local 16-bit variable table at `0x801a7520`)
  - `+0x3c` (`u32`): PC in **32-bit words** (starts at `1`, i.e. byte offset `4`, right after the `u32 byte_size` header)
  - `+0x40` (`u32`): RAM pointer to loaded script base
  - `+0x44` (`u32`): pointer to text window object (for `op 0x30`)
- Word 0 of every script file is `u32 byte_size` (`<= sector_count * 2048`).
- At `0x8014e928`, each instruction word's low byte (`b0`) indexes the opcode dispatch table at `0x80186e80` (entries
  `0x00..0x2b`, plus `0x2f` = `0x8015d9cc`, `0x30` = `0x80161c44` text/font engine, `0x31` = `0x80166b0c`).
- Byte 1 (`b1`) is the sub-opcode; byte 2 (`b2`) is commonly the addressing-mode flag (`0` = direct `u32` file offset,
  `!= 0` = indirect `u32[]` offset table indexed by `b3` or local variable `b3 & 0x7f` when `b3 & 0x80` is set).
- **File-loading opcodes:**
  - `op 0x09 sub 1` (`0x80149630`): load child script into script slot table `0x801a71a8`
  - `op 0x09 sub 2` (`0x801497e4`): load `VRAM` / binary asset into table `0x801a7440`
  - `op 0x09 sub 3` (`0x80149998`): load data directly into a script-local buffer
  - `op 0x09 sub 4` (`0x80149b14`): load audio (`VAB`/`SEQ`) into `0x801b6600`
  - `op 0x30 sub 0xff` (`0x80166480` -> `0x80166700`): load font file into slot `b3`

## Complete `DATA00.DAT` block inventory (**verified** via BFS from boot script `0x80185470`)
Walking `op 0x09` and `op 0x30 sub 0xff` recursively from the EXE's boot script (`0x80185470`) discovers **3,692 blocks**
covering **64,251 / 65,191 sectors (98.56%)**:

| Category | Blocks | Sectors | Size | Magic / notes |
|---|---:|---:|---:|---|
| `SCRIPT` | 1,842 | 23,613 | 46.12 MB | Word 0 = `u32 byte_size` (1,527 unique script bodies; 997 contain JP text) |
| `VRAM` | 890 | 28,393 | 55.46 MB | Magic `VRAM` + `u32 offsets[]` (`0xffffffff`-terminated) + standard PS1 `.TIM`s |
| `ASSET_OTHER` | 403 | 10,428 | 20.37 MB | VAB `.VB` waveform bodies, 3D/TMD/sprite/animation binaries (no text) |
| `VAB` | 372 | 857 | 1.67 MB | Magic `pBAV` (PS1 VAB soundbank headers) |
| `HEAD` | 97 | 306 | 0.60 MB | Magic `HEAD` (3D/animation headers; no text) |
| `SEQ` | 84 | 288 | 0.56 MB | Magic `pQES` (PS1 SEQ music) |
| `FONT` | 4 | 404 | 0.79 MB | Header `65 00 0f 00` (12 / 117 sectors, 129 / 52, 30476 / 117, 55735 / 118). The name editor references the last at 54644 +0x1d14. |

### Unreferenced / gap sectors (940 sectors = 1.44%, 21 gaps)
- **verified** (full-archive descriptor scan): the remaining 940 sectors consist of 14 unreferenced `VRAM` packs (including
  sector 0..11) and unreferenced/cut scripts whose `DataRef`s sit unused in contiguous descriptor arrays or have zero
  references anywhere in `DATA00.DAT` / `SLPS_027.12` — for example:
  - `sec 61799` (44 sectors): unreferenced duplicate of live chibi scene `sec 55561` (`あら…？^m君、新入生ね？`).
  - `sec 62390` (11 sectors): unreferenced `ミニキャラ劇　メニュー` (`La6201`, `La6202`, ...) sitting right after the active
    descriptor at `+0x1240` in `sec 38872` (leftover dev test menu).
  - `sec 52391`, `54593`, `38928`, `57181`, etc.: unreferenced entries in descriptor pools of `sec 55716` / `39159` / `39683`.

## Top-level script hierarchy (**verified** from boot script `0x80185470` and hub tables)
The boot script (`0x80185470`) loads global UI (`VRAM sec 65135`), main font (`sec 12`), and dispatches on `var[0x13]`:
- `var[0x13] == 0` -> **`sec 55716`** (16 sec): **Main Game / Scenario Hub**
  - Contains a **1,208-entry scene table** (`+120`, `+1040`, `+5308`; `sec 39644..`) covering every main story scene!
  - Contains a **28-entry chibi/mini-chara event table** (`+4324`, `+5368`; `sec 54665..55685`).
  - Contains a **7-entry system/UI table** (`+628`; `sec 39219..39289`).
- `var[0x13] == 1` -> **`sec 25712`** (14 sec): **Memory Card Load / Save UI** (`VRAM sec 24396`).
- `var[0x13] == 2` -> **`sec 59758`** (12 sec): **Omake / Extras Hub** (9-entry table at `+1380`: 3D viewer `sec 26009`,
  gallery `sec 26005`, bonus minigame `sec 25927`, sound test `sec 25925`, trailers/dramas `sec 25913..25859`).
- `var[0x13] == 3` -> **`sec 38872`** (3 sec): **Options Menu** (`VRAM sec 62348`, child `sec 39158`).
- `var[0x13] == 4` -> **`sec 59281`** (113 sec): **Ending Staff Roll / Credits** (10 credit `VRAM` packs `sec 24428..24807`).
- Title Screen controller: **`sec 65111`** (24 sec, `VRAM sec 5509`).
- *Gochachiru* (Pandora Max Vol. 5) Promo Trailer: **`sec 58784`** (83 sec, 18 `VRAM` packs `sec 27043..27778`).
- CG / Background preload table: **`sec 57046`** (4 sec, 225 `VRAM` packs `sec 15526..`).

## `VRAM` TIM container format (**verified** across all 904 `VRAM` packs / 4,861 TIMs)
```
0x00            char[4]   "VRAM"
0x04            u32[]     Byte offsets to each TIM relative to "VRAM", terminated by 0xFFFFFFFF
offsets[i]..    TIM       Standard PS1 .TIM image (magic 0x00000010, 4bpp [2,804] or 8bpp [2,057])
```
- Some TIMs within a `VRAM` pack omit their own CLUT (`has_clut == 0`) and share a CLUT uploaded by an earlier TIM in the
  same `VRAM` pack (e.g., highlight/alternate states in `sec 24396`).
- Repacking a `VRAM` pack only requires updating the `offsets[]` array and the caller's `DataRef` if sector count grows.
