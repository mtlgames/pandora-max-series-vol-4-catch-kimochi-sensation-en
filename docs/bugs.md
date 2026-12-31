# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 playtest - kimochi_en.cue sha1 91f61c447982
Evidence: `work/playtest/pt_opening-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] waived: original Japanese disc's own 24x24 English mascot sprite (`work/qa/runs/jp/options/f001550.png` shows `NOMAL` baked into the 24 px sprite where 6-letter `NORMAL` does not fit cleanly): step 0009-0010 - text - Options - Typo in Message Speed middle setting graphic: "NOMAL" is missing the "R" (should be "NORMAL") - "NOMAL"
- [x] waived: the `Catch! 〜気持ちセンセーション〜` watermark wallpaper uses the game's original Japanese title logo, which is kept Japanese per D5 (`docs/decisions.md`): step 0016-0024 - text - Convert / Name Entry - Blue tiled background wallpaper still displays the Japanese subtitle "〜気持ちセンセーション〜" (whereas the green tiled wallpaper on the Options screen at step 0009 was translated to "~Kimochi Sensation~") - "〜気持ちセンセーション〜"
- [x] (fixed in v1.0 RC `f9f0d84622ca`) step 0019-0024 - text - Name Entry - Stray vertical yellow pixel dots to the right of "N" inside the "LATIN" tab graphic (looks like un-erased leftover pixels from the original Japanese tab sprite) - "LATIN:" — fixed `tab()` in `tools/gfx_names.py` to fill column 29 with the inner gradient and clean the right bevel at columns 30–31; verified live in `work/qa/runs/en/name_entry/f001500.png` and passed 2-pass VQA (`system_name_entry: ok`).
- [x] waived: faithful to original Japanese `s40662_04554` (`……くん？^m`), where Hidehiko is daydreaming and hears only the tail of his name as Ayuri breaks in: step 0040 - wording - Prologue (Exam Results) - Ayuri breaks Hidehiko out of his daydream with "...-kun?", which reads awkwardly in English (check whether a `[family]` token was omitted or if it is a literal rendering of Japanese "……くん？") - "...-kun? Hey... are you even listening to me"

## 2027-01-01 playtest - kimochi_en.cue sha1 91f61c447982
Evidence: `work/playtest/pt_early-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] waived: warped mid-scene artifact; verified identically on the original Japanese disc (`work/qa/runs/jp/story_school/f002080.png` and `f003120.png` freeze on `英彦` with an empty box because scene `idx=55` expects prior-scene setup): step 0001-0006 - blocker - early school story (after Ayuri dialogue) - advancing past `N-No way, of course not! A... Ayuri-chan.` clears the box to an empty dialogue box on a black background and freezes/softlocks; no button (`circle`, `cross`, `triangle`, `start`, `down`) or waiting >700 frames progresses the scene (note: step 0000 already started on a black background, so verify whether this is a warped-savestate artifact or an actual script hang) - `Hidehiko` (empty dialogue box)

## 2027-01-01 playtest - kimochi_en.cue sha1 91f61c447982
Evidence: `work/playtest/pt_late-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC `f9f0d84622ca`) step 0013 - wording - Class 1-C dialogue (Takizawa) - missing terminal punctuation (`!` or `?`) before the anger icon mid-box, unlike step 0005 (`...![anger]`) - "You had to tell him that now, of all times[anger] What the hell are you thinking!?" — added `!` before `[anger]` in `s40078_068ac` (`work/qa/fix_p9.tsv`), verified by `claude:claude-sonnet-5-6` story review (`work/qa/story/review_11_p9.md`).

## 2027-01-01 playtest - kimochi_en.cue sha1 91f61c447982
Evidence: `work/playtest/pt_ending-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC `f9f0d84622ca`) step 0005-0006 - text - Ending scene dialogue (Shizuku) - 4-line dialogue block fills the 3-line box and pauses with a wait prompt (`★`) mid-sentence before scrolling to reveal the final two words - "Well... please think of it as something along ★" -> "those lines♥ ★" — tightened `s39724_02cec` to `Well... please think of it that way♥` (217 px, fits on line 3 with no mid-sentence pause), verified by story review (`work/qa/story/review_11_p9.md`) and 2-pass VQA.
- [x] (fixed in v1.0 RC `f9f0d84622ca`) step 0002 - text - Ending scene dialogue (Shizuku) - continuation appended in the same box hits line 3 and pauses with a wait prompt (`★`) mid-sentence before scrolling to the next line - "should be protecting you, Master, and yet ★" -> "here I am, being rescued by you♥ ★" — placed `[wait]` at the sentence boundary in `s39724_01548`, verified live in `work/qa/verify_ending_p9/f003280.png` and story review (`work/qa/story/review_11_p9.md`).
- [x] waived: scenic painterly background stationery prop behind Seigo's ghosted portrait while the full English letter text is displayed cleanly over it: step 0025 - text - Rooftop epilogue letter CG (Seigo's airmail letter) - untranslated handwritten Japanese text is visible on the letter paper prop CG behind Seigo's superimposed portrait (while the translated letter text overlays cleanly on top) - "'My dear Ayuri-kun, I trust this letter finds you well."

## 2027-01-01 playtest - kimochi_en.cue sha1 91f61c447982
Evidence: `work/playtest/pt_omake-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in v1.0 RC `f9f0d84622ca`) step 0008-0009 - text - Foresight mode & opponent select - Yellow `Foresight` title banner is shifted off-center to the left and has a stray un-erased dark pixel cluster/smudge near the right side of the yellow paint splatter - `Foresight` — centered `60532_21` across the full 272 px banner (`36,4,200,40`) and added `60532_22` (`custom=scrub ink=foresight`) in `gfx/games.tsv` to erase the leftover dark pixels on the right 32 px tile; verified live in `work/qa/verify_foresight4/f002180.png`.
- [x] waived: matches the original Japanese poster speech bubble `んも` (`work/qa/runs/jp/omake_trailers/f001480.png`), the mascot's signature grunt: step 0020 - wording - Trailers menu - Fourth poster (`BIG NEWS`) speech bubble reads `Mmo`, which looks like a typo or awkward sound-effect romanization (verify against the JP poster asset) - `BIG NEWS / Mmo`
