# Phase 4 extraction

Run `python -X utf8 tools/extract.py check` from the repo root. It verifies the disc against
`rom.sha1`, checks both unpacked file hashes, reconstructs the original ranges and compares
every JSON source field. Use `python -X utf8 tools/extract.py dump` to create missing files.
It refuses to overwrite existing files. The target field defaults to `en` and follows `--lang`.

## Verified coverage

The walk from the executable's boot script follows direct and indexed VM loads to 1,842
scripts. The sector survey adds 30 scripts outside that graph, including duplicates.
Eight of those have extracted records, marked `cut script`. The 1,006 script JSON files
and `exe.json` contain 46,553 records covering 3,894,825 bytes and 93,056 pointer words.
There are 39,196 translation entries (25,212 distinct source texts) and 7,357 data rows.
These counts use physical string addresses, including aliases only once per target.

The check uses the local `tools/tbl.py` codec with CP932 pairs and `tbl/jp.tbl` overrides.
Every distinct payload must encode to exactly its original bytes. Each occurrence must
match that decoding. The SHA-256 in `tools/extract.py` pins the reviewed offsets, sizes,
groups and references. The check rejects overlapping rows, missing files and extra files.
It also checks compiler-padded literals, unaligned kana runs in every script, default name
locations and longer kana runs in the remaining archive and EXE. The only residual pair
in the script scan is a binary pattern at sector 58246 +0x1ff0.

The coverage check concerns original string storage. It cannot establish whether every
row is displayed, what the actual box width is, or whether graphics and runtime-generated
labels are translated. Those require the marker build and emulator QA.

## How to use the JSON

- `s48928_00430` means sector 48928, byte offset 0x430 from the script start.
  `exe_011e4` uses an EXE file offset. `ptr` lists decimal byte locations of pointer
  words in the same file or script. For indirect references these are table cells.
  The two EXE boot words are relative to file offset 0x45c70. The other two names
  have immediate address loads at 0x80168518 and 0x80168530 and must stay in place.
- `max` is the source payload length in bytes, excluding alignment and terminators.
  `box` gives the source group pending actual width measurements. `append` records
  are fragments assembled by 0x30/0x17. Include control-only fragments when measuring
  assembled pages. A `buffer` row lists display and destination references together.
  Split at the next used destination or end of the fill. Leave room for a terminator
  and check all users before expanding into apparently unused space.
- `literal` denotes 77 additional strings without confirmed display pointers. Examples
  include quiz rules in 58333 and spot-the-difference instructions in 28216–28448.
  Nothing shows them: no word of their script holds their offset at any alignment, while the same
  search finds every string with a pointer (0 of 68 against all of the others, 22 scripts). The build
  leaves the ones whose English is longer than their place in Japanese and lists them in `work/insert.txt`.
- Preserve `^` commands, wide spaces, heart and custom button tokens. Check the short
  `^W10` and `^W-1` forms in 48808, 51352 and 54665 before wrapping. Quiz answer
  `s38981_00fc4` ends in a single ASCII space. Its odd byte count is original.
- Name entry in 54644 has two 8-byte and two 16-byte name fields plus 264 keyboard
  records. Keyboard data requires coordinated changes to the input maps and displayed
  grids. Translate the prompts and tab labels too.
- The 16-byte fields at 25712 +0xe30 and 25726 +0xf38 touch the next record.
  The three 64-byte card titles start immediately after the four-byte SC headers.
  Preserve PS1 card encoding and dynamic name/number positions. The adjacent table
  of fifteen four-byte slot numbers ends at the ASCII save identifier in each script.
  Keep identifiers unchanged.

## Disassembly and false matches

At 0x8016259c the 0x30/0x0c handler sets window +0x1038 and resets +0x103c.
It consumes no string pointer. Opcodes 0x00/0x0b and 0x00/0x0c at 0x801456d4
and 0x801456e0 advance PC by two words. The following jump skips the diagnostic.
The check decodes 36,339 such labels and 3,984 skipped fade messages separately.
These include the hako diagnostics. They are excluded from translation.

In 45571 the jump at +0xb4c targets +0xb30. Treating the operand as a display opcode
would invent a pointer at +0xb54 into the middle of the line at +0xbfc. Likewise a
table entry equal to 0xb30 in 39158 would count the next table cell twice.
