# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc files, prior work, boot timeline, uncompressed EXE RAM map, free space candidates | **verified** |
| [archives.md](archives.md) | `DATA00.DAT` sector addressing, zero compression, script VM, 3,692-block inventory, `VRAM` TIM format | **verified** |
| [text.md](text.md) | `op 0x30` VWF text engine, Shift-JIS + custom codes, all 20 `^` control codes, four fonts, Phase 2 warp leads | **verified** |
| [marker.md](marker.md) | English font, script IDs, box budgets, diagnostic disc and remaining fit work | See the scope of each check |
| [extraction.md](extraction.md) | Phase 4 source ranges, script JSON, pointer and buffer rules, corrections to the recon counts | **verified** |
| [graphics.md](graphics.md) | complete graphics-text survey across all 904 `VRAM` packs (3,962 unique TIMs) and `CATCHOP.STR` | **verified** |
