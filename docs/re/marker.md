# Diagnostic disc and width measurements

Run `python -X utf8 tools/marker.py check` at the repository root. This rebuilds
`build/marker.bin` and its cue, smoke-tests the opening, exercises the viewer,
runs `boxes.py`, cold-boots the 44 warp scenes and plays the name-entry route.
Use `build` for repacking alone or `probe` to repeat just the viewer and box check
on an existing diagnostic build. The regular build and the translation JSON stay separate.

## Looking up a marker

The two files under `work/qa/marker/` are regenerated on each build.

- `index.tsv` maps the sector and offset ID to the screen group, visible tag
  and exact bytes. Look up the tag **within the current script**. A short
  name like `11` in the prologue is a two-character tag. The corresponding
  records are `s40662_00958` (speaker) and `s40662_00974` (dialogue).
- `text.tsv` is the full width-gate input. It has one row per marked source
  address. Variables reserve the width of four 16 px cells per name. Keep
  the control stream and verify assembled pages separately before insertion.
- `tour/` contains real scene screenshots and states. The marker strings fit
  in place without changing a single pointer, script size or load address.
  Short payloads get bare IDs, longer ones get brackets and test text. Blank
  space in any replacement stays within its original allocation. The odd
  byte at the end of the quiz answer becomes padding.
- `proof/` contains separate measurements of the full pixel budgets. The
  native viewer drives the same text window through the rectangles in
  [boxes.tsv](../boxes.tsv). Its test strings use a representative local ID,
  fill the first and last lines and number intermediate rows. The pen must
  land at the predicted pixel and every foreground pixel in both boundary
  lines must appear. The four ASCII probes also check double spaces.
  `probe.lua` identifies the sample IDs. It is generated locally.

## Font and player names

The renderer already handles proportional widths. Use `english.encode` for
printable ASCII only. Emit commands and button icons separately. The empty
range 849e–84fc is indexed with the game's 191-column stride. The new glyphs
use 2bpp index 1 for the face and 3 for the outline. The default advance is
the glyph width plus one. A literal caret uses a glyph, never a command byte.
Equal bitmaps share offsets. Repacking is bounded to each original bank.
The two-byte choice keeps VM indexing, text commands, append offsets and
save layout compatible. It does not provide extra string storage.

The fourth bank is loaded through 54644 +0x1d14 (DataRef 7600d9b7).
It uses 15 px letters and 1 px spacing for the grid. Its English alphanumeric
codes alias the corresponding fixed-pitch glyphs. In the proportional banks
the native Latin codes instead alias the new English art, so letters typed
on the existing keyboard can also render in messages. `entry/` shows
R2 twice to reach Latin, A and lowercase i, then Select to restore defaults.
The tab graphics, button legend and instruction overlay belong to VRAM pack
57273. Changing the script literals alone leaves these graphics in Japanese.

Rin and Jay are deliberately odd-length test names. The fourth cell is an
ideographic space and contributes 16 px even during ^N substitution. The
original fields still hold four two-byte cells each. Do not turn this into a
four-letter glossary limit. Resolve full-length default names and name input
during insertion, including the PS1 card title and pre-existing save data.
The shell only accepts its normal character set. Preserve the leading 13
positions of each 32-cell SC title for dynamic data. The card probe previews
the title in two halves in-game. It does not test the console's card browser.

## Coverage and insertion handoff

- `windows.destinations` follows 30/0a (rectangle) and 30/0b (display) to the
  destination of every 30/17 append. This distinguishes speakers from
  dialogue, narration, upper strips, indented options and conversion text.
  For one-row options or shorter strips keep the actual opening height.
  The group height is a ceiling. Page advances, scrolling and star placement
  still depend on the caller. Retain ^S, ^M and ^L boundaries.
- 39,191 records receive diagnostic text. The six entries in `windows.SCRATCH`
  include one already classified as data. They are a card name field and
  placeholders written by 31/17 and 31/18 for converted names and times.
  The remaining data rows include control-only strings, input maps, staged
  text and slot numbers. Do not dispatch them as dialogue.
- Keep the 77 literal candidates available for translation. No direct display
  address was established for these during extraction. The unused alternatives
  and duplicate rules may never appear. Keep storage intact until their uses
  are proven. The extra question pointers in 38995 put the first answer at
  +0xb04 instead of +0xad4.
- Use the pixel column and the line count following x,y in the note column.
  A dynamic chibi window can be smaller than its VM width. The first station
  shot has about 96 px between sides, the second about 148. Preserve the
  88 px inner limit on the narrow example. Recheck moving windows in context.
  For 5204 the same table supplies the caption below art and the side column.
- A stress shot proves rendering at the specified position and width. The
  viewer uses the prologue background, so it cannot prove every menu frame,
  unused script, animation or alternate placement. The warp tour samples
  actual layouts. Phase 7 still needs assembled-page wrapping, validation of
  the final byte counts including terminators, and any relocation for growth.
  Phase 8 checks the final artwork and every translated page in context.
