# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Last build: unpatched, equal to the dump (2026-12-31).
- **Done:**
  - Phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck and smoke pass, identity
    disc rebuild verified (`tests/test_identity.py`).
  - Phase 1: complete research and recon documented and verified in `docs/re/`:
    - [disc.md](re/disc.md): no earlier English/fan patches found; `SLPS_027.12` is uncompressed (`0x80140000`, entry
      `0x801824e8`, `$gp 0x8018f6cc`, heap `0x80010000..0x8013ffff`, BSS `0x8018f748..0x801ffcc7`); `ZTRACK.DAT` is
      27.6 MB of `0xFF` padding; `PANDORA.STR` (195 f, EN only) and `CATCHOP.STR` (1,464 f, burnt-in credits/lyrics).
    - [archives.md](re/archives.md): zero compression in EXE or `DATA00.DAT`; `DATA00.DAT` (65,191 sectors) has no
      central index — scripts embed 8-byte `DataRef {archive_id=0, (cnt<<24)|sec}` descriptors read by `op 0x09` and
      `op 0x30 sub 0xff`. BFS from the EXE boot script (`0x80185470`) maps 3,692 blocks (98.56% of disc: 1,842 scripts,
      890 `VRAM` TIM packs, 3 fonts, 372 VAB, 84 SEQ, 97 HEAD, 404 other).
    - [text.md](re/text.md): single shared `op 0x30` engine (`0x8015f380..0x80166b0c`) with **native proportional VWF**
      already built in (`glyph.width + char_spacing`), no BIOS `Krom2RawAdd` calls, 2-byte Shift-JIS (`0x8197` `＠` = ♥)
      + custom 2-byte glyphs (`!?`, `!!`, `L1`, `R1`, etc.), all 20 `^` control codes decoded, 3 fonts (`sec 12`, `129`,
      `30476`), ~25,216 unique JP strings across 997 scripts via `op 0x30 sub 0x0b` (direct/indirect) + `sub 0x17`
      (staging-buffer `strcat`), plus 2 copies of protagonist default name (`里見`/`英彦`) in the EXE.
    - [graphics.md](re/graphics.md): complete survey of all 904 `VRAM` packs (3,962 unique TIMs) via visual QA sweeps:
      title/menus, save/load, options, name entry, data convert, town/school maps, scene/episode/ending cards, full
      credits roll (10 VRAM packs), minigames, Sound Test (57 TIM track titles), Photo Studio, Graphic Gallery, Omake
      Vol. 1–3 strategy guides/Q&A, 4-koma comics, *Gocha-Chiru!* cartoon, and 6 trailers.
- **Next:** Phase 2 (Debug tool). Build `tools/debug/scenes.tsv` and Lua warp hook using the verified dispatchers:
  - Boot script (`0x80185470`) `var[0x13]`: `0` Main Hub (`sec 55716`, with 1,208-entry scene table + 28 chibi events),
    `1` Save/Load (`sec 25712`), `2` Omake Hub (`sec 59758`, 9 modes), `3` Options (`sec 38872`), `4` Credits (`sec 59281`),
    plus Title (`sec 65111`), *Gochachiru* Trailer (`sec 58784`), and leftover mini-chara menu (`sec 62390`).
  - Also build the in-game string viewer (`op 0x30` box) and save-editing `--sav-cases`.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run); dump hash against Redump.
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc
  and check the keyboard moves the menus; compare the dump's hashes with Redump.
