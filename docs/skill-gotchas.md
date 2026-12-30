# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md`: disc tests that pack an image into pytest's default `tmp_path` leave 578 MB per image in the shared `pytest-of-<user>` folder and spend longer cleaning up than testing (32 s against 10 s here). Pass `--basetemp work/pytest/<file>` per test file, one image per file so they run side by side, and hardlink the unpacked tree (`copytree(copy_function=os.link)`, unlink before writing an edited file).
- `references/setup.md`: `emu.py --selfcheck` can pass on "input reaches the game" because a button skipped the opening movie to black; look at one longer route's sheet too.
