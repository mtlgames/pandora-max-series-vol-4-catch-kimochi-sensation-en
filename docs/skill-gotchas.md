# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md` — Search every sector boundary for font headers. The editor loads a fourth bank with fixed-width Latin glyphs, even when name substitution works in dialogue.
- `references/emulator-qa.md` — A pen update followed by three settle frames still captured stale sprites in some PCSX-Redux viewer shots. Twelve frames and a check against the expected ink catch this.

- `references/platform-ps1.md` — Catch's space-filled VM destinations can touch the next buffer or instruction without a NUL. Split at other destination pointers and the end of the fill before calculating capacity.
- `references/pipeline.md` — A little-endian offset of 0xb30 looks like the display opcode. Check jump operands and pointer tables before accepting an apparent reference inside another string.

- `references/platform-ps1.md`: disc tests that pack an image into pytest's default `tmp_path` leave 578 MB per image in the shared `pytest-of-<user>` folder and spend longer cleaning up than testing (32 s against 10 s here). Pass `--basetemp work/pytest/<file>` per test file, one image per file so they run side by side, and hardlink the unpacked tree (`copytree(copy_function=os.link)`, unlink before writing an edited file).
- `references/setup.md`: `emu.py --selfcheck` can pass on "input reaches the game" because a button skipped the opening movie to black; look at one longer route's sheet too.
