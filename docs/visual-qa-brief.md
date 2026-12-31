# Visual-QA reviewer brief - Pandora Max Series Vol. 4: Catch! Kimochi Sensation

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (outside the standing non-bugs listed below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink, or the game's 3D-spinning yellow advance star (`★`) caught edge-on as a narrow diamond/spindle;
- a map or scene still loading after a warp, or a blank/black transition frame between scenes or trailer slides;
- anything identical in the original's sheet;
- the Japanese subtitle logo `〜気持ちセンセーション〜` under `Catch!` on the title screen, in the opening movie (`CATCHOP.STR`), and in the tiled blue/tinted background wallpaper behind menus (Save/Load, Data Convert, Name Entry, Minigames) is intentionally kept Japanese as part of the game's title logo (D5, D9); the Options screen used English `Kimochi Sensation` in the original Japanese game;
- the name entry screen shows only the Latin/ABC keyboard page with 8-letter slots and no kana/kanji tabs (D13);
- the fan-art postcard `63541_02` has an unreadable yellow scribble left as artwork, and the small English notes on `63478_02`, `63541_05`, `63541_07`, `63604_04` and initials `NS` on `63541_06` are per D14;
- long speaker names (such as `Old Man Sakura`, `Girl with Glasses`, `Chizuru's Grandma`) extending past the right edge of the 80 px pink nameplate tab on a single line match the original Japanese game's behavior (where 6-8 character names like `眼鏡をかけた少女` extend past the tab in the same 160 px single-line window);
- the developer debug menu (`debug_menu`, leftover screen) is unreachable in normal play;
- in the `cover` sample sheets (`cover_dlg_*` for dialogue boxes, `cover_full_*` for speakers, room names, quiz answers, rules, letters), the host Prologue scene's background (including bright tree leaves and brick highlights) stays behind the injected text at its real in-game box coordinates, and the viewer appends an advance star (`★`) after each string (so strings whose original Japanese ends in a trailing newline `^m`, such as convert/help pages, show the viewer's star on the line below): judge only the injected text (fit, glyphs, breaks, no truncation/clipping/garbage);
- in the Rubbish Blazon trailer (`trailer_rubbish_01`), Alfred's dialogue box reuses a single 12 px dot tile three times in a row (`.  .  .`) identically to the original Japanese trailer's `・・・` sprite layout;
- in the Rubbish Blazon trailer (`trailer_rubbish_02`, frame 3640), Irisha's dialogue box reuses a single 16 px full-width wave-dash (`~`) tile twice (`"Al~, are you doing okay~?"`) identically to the original Japanese trailer's `～` sprite layout;
- in the credits (`credits_credits_02`, frames 3300 and 3520), the cast/character names flash solid white on the cream background during their fade-in animation identically to the original Japanese credits;
- in the Mansion of the Calling Dead trailer (`trailer_mansion_01`, frame 1960), a pale twig pixel in the forest background photograph sits just left of "Seven men and women..." identically to the original Japanese frame;
- in the Gocha-Chiru bonus cartoon (`omake_gochachiru_01`), the hopping yellow mascot character is part of the original animation and crosses over the scrolling title and subtitle (visible at `f001960`/`f002240` in JP and `f002800` in EN due to minor disc-load frame offset);
- in the Gocha-Chiru trailer (`trailer_gochachiru_03`), the sliding announcement banner (`Tons of new...`) scrolls across Chiru's dialogue box identically to the original Japanese trailer;
- in 1x `cover_full_*` contact sheets, the game's 8x16 proportional font draws `,` as a 2-pixel diagonal (distinct from `.`, a 1-pixel dot); over bright background pixels at 1x contact-sheet scale its 1-pixel lower tail can appear faint (verified native-size commas on `p15600`);
- `stress_wide_name` and `stress_max_all` use the 8-letter wide test name `WWWWWWWW` (and `stress_short_name` uses `A`/`B`).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
