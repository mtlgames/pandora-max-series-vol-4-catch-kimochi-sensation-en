# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract scripts and executable strings.
- **Done:**
  - Phase 0: repo wired (hooks, `rom.sha1`, build, check), tools fetched, emulator selfcheck and smoke pass.
  - Phase 1: complete research and recon documented and verified in `docs/re/` (`disc.md`, `archives.md`, `text.md`, `graphics.md`).
  - Phase 2: full headless debug tool built and verified (48/48 pass, 0 duplicate/blank shots, no `--debugger` required):
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 44 cold-boot scenes skipping both opening FMVs via `BOOT` (`0x80185470`) RAM bytecode patch — covering Title, Options, Load/Save, Data Convert, Name Entry, Credits (`f2400`), Gochachiru Trailer, leftover Dev Debug Menu (`sec 39217`), Prologue, Story scenes/quiz/final showdown/ending, Chibi 0–1, Town & School 1F–4F maps, Item Inventory, Omake Hub + all 9 Omake modes (100% unlocked), all 5 Minigames, Vol. 1–3 Strategy Guides, and Illustration Gallery.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `tests/test_save.py`: exact save format & 32-bit word-sum checksum (`0x8015e158`/`0x8015e1c8`, payload `0x500` B at `block+0x204`, covering `0x801a74a0`, `0x801b4f50`, `0x801a7320`, `0x801b4c20`), PS1 MC directory XOR, auto-captured game-written base (`work/saves/base.mcd`), and 4 edited save fixtures (`work/saves/case_*.mcd`) boot-verified via Title → Continue → Slot 1 → Yes (`--sav-flag 0x801a8930=0x4c`).
    - `tools/debug/string_viewer.lua` + `tools/debug/view_strings.py`: renders any string IDs through the game's real `op 0x30` VWF dialogue box (~5 frames/string, GPU double-buffer settled, color/dim reset per string), logs `TEXT <id>` for `textcover.py`, and produces 2× zoomed dialogue-box contact sheets (`work/qa/viewer_check/sheet.png`).
  - Phase 3: `python -X utf8 tools/build.py --identity` passed on 2026-12-31 at 02:54 Sydney time. A fresh unpack and repack matched both the original dump and `build/identity.bin` byte for byte (578,142,768 bytes, SHA-1 `5fd66572f631aa930fb55f387a33961d4ef376b8`). All six tests passed, including `tests/test_identity.py`. The 2,100-frame smoke test on `build/identity.cue` passed (`work/qa/identity_smoke/`).
- **Next:** Phase 4. Use `docs/re/text.md` and `docs/re/archives.md` to extract the script and EXE strings. Test byte-exact decoding and re-encoding of every string and verify full coverage against the original text ranges.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run); dump hash against Redump.
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and check the keyboard moves the menus; compare the dump's hashes with Redump.
