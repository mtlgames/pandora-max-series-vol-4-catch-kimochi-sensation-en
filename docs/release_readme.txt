Pandora Max Series Vol. 4: Catch! Kimochi Sensation — English Fan Translation v{VERSION}
======================================================================================

Unofficial English fan translation for PlayStation (SLPS-02712, Japan).
No game files or pre-patched disc images are distributed. You must supply
your own dump of the original Japanese disc.

Translation status
------------------
- Dialogue & story (Prologue, Main Story, Endings, Side Stories, Chibi Skits,
  Cameos, Gocha-Chiru!): Translated (100% — 25,125 entries / 36,350 reachable
  lines verified, 0 leftover Japanese)
- Menus, maps, items, minigames (Quiz, Foresight, Obstacle Race, Rainbow Peak,
  Placement), save/load, Data Convert: Translated (100%) with proportional VWF
  English font and automatic word-wrap
- Name entry: Full Latin keyboard (A-Z, a-z, 0-9, . - ' ! ?), up to 8 letters
  per name
- Graphics with text (menus, maps, cards, minigames, strategy guides, gallery,
  trailers, Gocha-Chiru!): Translated (1,399 redrawn pictures); original
  Japanese title logo kept
- Opening movie (CATCHOP.STR): Block-level English song credits, lyrics, and
  shirt nametag; Japanese title logo kept (PANDORA.STR is already English)
- Ending staff roll & credits: Translated (100%)

Supported base disc (Redump, SLPS-02712)
----------------------------------------
Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).bin
  {BASE}
Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).cue
  126 bytes, CRC32 E034F1DC, SHA-1 ce5ed403d76fac48ad26282a16a67b1f407a0b28

Expected patched output
-----------------------
  {PATCHED}

How to apply the patch
----------------------
1. Use Delta Patcher (https://github.com/marco-calautti/DeltaPatcher) or
   xdelta3 on the command line:
     xdelta3 -d -s "Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).bin" CatchKimochiSensation_EN_v{VERSION}.xdelta kimochi_en.bin
2. Create a matching kimochi_en.cue file beside kimochi_en.bin:
     FILE "kimochi_en.bin" BINARY
       TRACK 01 MODE2/2352
         INDEX 01 00:00:00
3. Boot the patched .cue from a cold boot. Do NOT load old Japanese savestates
   (savestates retain old code, pointers, and VRAM). In-game memory card saves
   are compatible, though names saved on a Japanese card stay as saved.

Testing & compatibility
-----------------------
- Verified via headless cold-boot QA tour (66 scenes, 144 contact sheets),
  full 15,785-page text renderer verification (22,281/22,281 strings shown),
  and multi-chapter playtesting in PCSX-Redux (QA fork) with SCPH-5500 BIOS.
- Controls (Japanese PS1 layout): Circle = Confirm, Cross = Cancel,
  Triangle = Highlight map spots / Sub-menu, Square = Items / Hide UI,
  Start = Skip movies / Confirm Name Entry, Select = Default Name.

Known issues & notes
--------------------
- Japanese title logo: the animated Japanese subtitle on the title screen,
  opening movie, and tiled menu logo watermarks remains Japanese (no official
  English logo).
- Fan-art postcards: three reader postcards in the Illustration Gallery have
  handwriting too blurry to read beyond two words; their English notes were
  written from the staff's captions.
- Original disc quirks preserved: quiz question 50 of sector 38995 repeats the
  appendix question over four teeth answers as on the Japanese disc; the
  Options screen's 24x24 mascot keeps its original "NOMAL" pixel label; Seigo's
  epilogue letter CG keeps faint decorative Japanese stationery behind his
  portrait while the full English letter text displays cleanly over it.
- Unreachable data: 68 unreferenced inline strings and two unloaded scripts
  nothing in the game points to or loads remain Japanese.

Credits & licence
-----------------
- Tools and English translation: MIT licence (source repository:
  https://github.com/mtlgames/pandora-max-series-vol-4-catch-kimochi-sensation-en).
- Fonts: original hand-drawn 2bpp Latin font (MIT), plus Liberation Sans/Serif/
  Narrow, Anton, Bangers, Comic Neue, Lilita One, and Patrick Hand for redrawn
  graphics (see docs/fonts.md in the repository for full font licences).
- This translation was made with extensive AI assistance (Claude by Anthropic).
  Bug reports and wording corrections are welcome on GitHub.
- Pandora Max Series Vol. 4: Catch! Kimochi Sensation is (c) Pandora Box.
  This project is unofficial and not affiliated with the rights holders.
  Do not share pre-patched discs.
