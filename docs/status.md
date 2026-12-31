# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started).
- **Done:**
  - Phases 0-5: repo, recon (`docs/re/`), debug tool (44 cold-boot scenes, 4 edited saves, string viewer), identity build, extraction, marker disc. Checks in `docs/status.json`.
  - Phase 6: the whole script (25,125 entries, 61 batches) is translated and reviewed (batches by Codex, the last story passes by Claude Sonnet, D11); all 20 story chapters have a current verdict. Every row of the graphics survey (`docs/re/graphics.md`) is redrawn: 1,391 images, plus the opening movie's credits, lyrics and shirt name (D9). The Japanese title logo stays (D5). `PANDORA.STR` has no Japanese. After the harness's review of phase 6: one "..." per pause everywhere (D12, 1,083 lines, checked), one more fan-art card redrawn, findings not taken listed at the end of `docs/polish.md`. After its second review: the small handwriting on the gallery postcards is English too (D14), six lines got their opening "..." back.
  - Phase 7: `tools/verify.py` unpacks the built disc and reads 36,350 English lines back through the game's pointers, 0 problems; `tests/test_writes.py` keeps the build inside its allowed ranges; `docs/polish.md` has no open line. `build/kimochi_en.bin` has SHA-1 `2c5e28b35f58ff9f6ff5cc89c9fc8223438a69ea` and passes the smoke test.
- **After a text change:** `batches.py fix FILE --only` (without `--only` the English spreads to every entry with the same Japanese; it put names into flower questions), then `batches.py chapters --out work/qa/story/chapters`, `qa_gate.py init`, and a new review of the chapter. Start the review only after refreshing the chapter file.
- **Next, phase 8:**
  - Port `tools/cover.py` and `tools/tour.py` from `../pandora-max-series-vol-5-gochachiru-en` (same engine; our `string_viewer.lua` differs in addresses). `cover.py` draws every English page with the game's renderer and gives `textcover.py` its string list.
  - Measure the heap peak across the tour (`init_heap(0x80010000, 0x130000)`, `docs/re/disc.md`): 471 scripts outgrew their sectors, so the big scenes use more memory than in Japanese. Nobody has measured this yet.
  - See each redrawn picture in the game at zoom 2, trailers included. So far only the opening movie and the 48 scenes and saves were run on the English disc, and nobody has given visual verdicts on them.
  - Some handwriting in the concept-art sketches (`gfx/sketches.tsv`) and on the postcard `63478_02` is a best guess; on `63541_05`, `63541_07` and `63604_04` it is written from the staff's captions (D14).
- **Open bugs:** none known.
- **Left Japanese on purpose:** 68 inline strings that nothing in the game points to (`docs/re/extraction.md`), and two scripts nothing loads (`s61799`, `s62401`; listed in `work/insert.txt`).
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run); dump hash against Redump.
- **Waiting on the user:** nothing holds up the work. When convenient: open `tools/pcsx/pcsx-redux.exe`, load the disc and check the keyboard moves the menus; compare the dump's hashes with Redump. Two choices to confirm: the English on three fan postcards whose handwriting nobody can read (D14: keep the invented lines, or leave the scribble), and the quiz question about the appendix whose four answers are teeth, a slip of the Japanese disc kept as it is (`s38995_022f0`, end of `docs/polish.md`; fixing it is one pointer).
