# Pandora Max Series Vol. 4: Catch! Kimochi Sensation English translation

Unofficial English fan translation of **Pandora Max Series Vol. 4: Catch! Kimochi Sensation** (PlayStation, Japan,
Pandora Box, 2000, SLPS-02712): the source text, redrawn graphics, assembly patches, and tools that build the patch.

This repository holds no game data or pre-patched disc images; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (Prologue, Main Story, all Endings, Side Stories, Chibi Skits, Cameos, Gocha-Chiru!) | Translated (100% — 25,125 distinct entries / 36,350 reachable lines read back, 0 leftover Japanese) |
| Menus, maps, items, minigames (Quiz, Foresight, Obstacle Race, Rainbow Peak, Placement), save/load, Data Convert | Translated (100%) with custom proportional VWF English font & auto word-wrap |
| Name entry | Translated — Latin keyboard (`A`–`Z`, `a`–`z`, `0`–`9`, `. - ' ! ?`), up to 8 letters per name |
| Graphics with text (menus, maps, cards, minigames, strategy guides, gallery, trailers, Gocha-Chiru!) | Translated (1,399 redrawn pictures); original Japanese title logo (`〜気持ちセンセーション〜`) kept |
| Opening movie (`CATCHOP.STR`) | Translated — block-level English song credits, lyrics, and shirt nametag; Japanese title logo kept (`PANDORA.STR` is already English) |
| Ending staff roll & credits | Translated (100%) |

Progress and verification details: [docs/status.md](docs/status.md).

## Supported base disc (Redump)

Match your dump against [Redump (`SLPS-02712`)](http://redump.org/discs/quicksearch/SLPS-02712/) before patching:

| File | Size (bytes) | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| `Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).bin` | `578,142,768` | `F9B433D8` | `fa33506479b4cc8ad09eb8a39520ce83` | `5fd66572f631aa930fb55f387a33961d4ef376b8` |
| `Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).cue` | `126` | `E034F1DC` | `c4698048c5b7a51c1ddeadddc1fdc353` | `ce5ed403d76fac48ad26282a16a67b1f407a0b28` |

## Applying a release patch

1. Patch your `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or `xdelta3`:
   ```sh
   xdelta3 -d -s "Pandora Max Series Vol. 4 - Catch! Kimochi Sensation (Japan).bin" CatchKimochiSensation_EN_v1.0.xdelta kimochi_en.bin
   ```
2. Place a matching `kimochi_en.cue` beside `kimochi_en.bin`:
   ```
   FILE "kimochi_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Always cold-boot the patched disc.** Do not load savestates taken on the Japanese disc (savestates carry old code,
   pointers, and VRAM). In-game memory card saves are compatible, though names saved on a Japanese card stay as saved.

Tested in **PCSX-Redux** (QA fork) with the Japanese `SCPH-5500` BIOS across a 66-scene cold-boot visual QA tour
(144 contact sheets), full 15,785-page text-renderer coverage verification (22,281/22,281 strings), and multi-chapter
playtesting.

## Known issues

- **Japanese title logo:** the animated `〜気持ちセンセーション〜` subtitle on the title screen, opening movie, and tiled
  menu logo watermarks remains Japanese (no official English logo).
- **Fan-art postcards:** three reader postcards in the Illustration Gallery (`63541_05`, `63541_07`, `63604_04`) have
  handwriting too blurry to decipher beyond two words; their English notes were written from the staff's captions (D14).
  `63478_02` was redrawn from a best guess at its pencilled notes.
- **Original disc quirks preserved:** quiz question 50 of sector 38995 (`s38995_022f0`) repeats the appendix question
  over four teeth answers on the original Japanese disc and is preserved as-is; the Options screen's original 24×24
  mascot sprite keeps its original `NOMAL` spelling; Seigo's epilogue letter CG keeps faint decorative Japanese
  stationery behind his portrait while the full English letter text displays cleanly over it.
- **Unreachable data:** 68 unreferenced inline strings and two unloaded scripts (`s61799`, `s62401`) that nothing in the
  game points to or loads remain Japanese (`docs/re/extraction.md`).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn graphics tables and source assets. |
| `tbl/` | Character tables, unit layout, and TIM inventory. |
| `asm/` | MIPS assembly hooks (`names.asm` for 8-letter Latin names and spacing). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+ with `pytest`, `Pillow`, `numpy`, and `opencv-python`, Windows x64 for `mkpsxiso` and `armips` as
wired here, and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/pandora-max-series-vol-4-catch-kimochi-sensation-en.git
cd pandora-max-series-vol-4-catch-kimochi-sensation-en
git config core.hooksPath tools/hooks
# mkpsxiso 2.30 (https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) goes in tools/mkpsxiso/mkpsxiso-2.30-win64/
# armips 0.11.0 goes in tools/armips/armips.exe
# copy your verified dump (.bin + .cue) to rom/ (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py    # -> build/kimochi_en.bin + .cue
python -X utf8 tools/check.py    # tests + text lint + quiz + graphics check
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Font licences are documented in [docs/fonts.md](docs/fonts.md).
This project is unofficial and not affiliated with Pandora Box. Do not share pre-patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
