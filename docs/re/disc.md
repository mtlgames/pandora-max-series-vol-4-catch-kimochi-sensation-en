# Disc

One Mode 2 data track, ten files, all in the root. Boot file `SLPS_027.12` (327680 bytes; header: load 0x80140000, entry
0x801824E8, stack 0x801FFFF0).

- **verified** (`tests/test_identity.py`, `tests/test_build.py`): dumpsxiso + mkpsxiso 2.30 with no edits gives the dump
  back byte for byte (.bin SHA-1 `5fd66572f631aa930fb55f387a33961d4ef376b8`), and an edited file reaches the image.
- **verified** (shots of the original disc): black until about frame 1000, Pandora Box logo at 1200-1400, song credits
  card at 1500-1600 (主題歌 「Catch! ...」), opening movie after it. The title logo (`Catch!` with a Japanese line under
  it) shows inside the movie at about frame 2000. The movie has Japanese lyric subtitles. Whether logo, credits and
  subtitles are burned into the STR or drawn at run time is not checked.
- **verified** (selfcheck; `work/qa/title` route): Start skips the movie; a screen with a photo collage follows.
- The dump's directory dates `PANDORA.STR` 2018-05-25, all other files 2000, and the file differs from byte 21 on from
  the Vol. 1 and Vol. 2 copies (dated 1999-08-09). Cause unknown (a wrong clock at mastering, or an altered dump): compare
  the .bin hash with Redump. Size 578142768 bytes, CRC-32 f9b433d8, MD5 fa33506479b4cc8ad09eb8a39520ce83.

The EXE names seven files (`\PANDORA.STR`, `\CATCHOP.STR`, `\DATA00.DAT`, `\XA00.XA` to `\XA03.XA`), not `ZTRACK.DAT`.
Sizes in bytes as dumpsxiso extracts them. Roles are **guesses** from the names unless marked.

| File | Size | Guess |
|---|---|---|
| DATA00.DAT | 133511168 | archive with everything else: scripts, graphics, minigames. Starts with u32 values that look like a tag, then offsets 40, 4716, 9348, 12572, ... ended by 0xFFFFFFFF, then a TIM header (0x10) |
| PANDORA.STR | 2279936 | company logo movie |
| CATCHOP.STR | 34199040 | opening movie |
| XA00.XA to XA03.XA | 130928128, 121957888, 77405696, 22836736 | voices, streamed music |
| ZTRACK.DAT | 27648000 | end padding (first 64 bytes are 0xFF) |
