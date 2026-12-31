# Playtester brief - Pandora Max Series Vol. 4: Catch! Kimochi Sensation

You play a translated PS1 build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/kimochi_en.cue`), a session dir of your own, and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` (a fresh savestate made on this build)
  to start near the scene. A savestate from an older build can show stale or garbled text: when the first screens of
  a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 60–80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/kimochi_en.cue --wait 900       # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION circle                                      # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 120 --every 45   # cutscene: several pages
python -X utf8 tools/skill.py play.py SESSION --back 2                                    # undo 2 steps
```
Each call prints one PNG path (and contact sheet paths if `--every` is used). Read that PNG with `read_file`, then
decide the next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- **Controls (PS1, Japanese layout):**
  - `circle`: Confirm / advance dialogue / select menu item
  - `cross`: Cancel / go back
  - `triangle`: Open sub-menu / Hide text box or view log (varies by mode)
  - `square`: Hide UI/icons (in gallery/photo modes)
  - `up` / `down` / `left` / `right`: Move cursor on menus, maps, and name-entry keyboard
  - `start`: Skip opening movies (`PANDORA.STR`, `CATCHOP.STR`), confirm name entry
  - `select`: Reset to default name on Name Entry (`Hidehiko Satomi`)
  - `l1` / `r1`: Move name-entry cursor left/right; switch pages in Sound Test / lists
- One to four presses per call. Batch presses only on a screen you understand (advancing linear dialogue); on a new
  screen or choice, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 90` or `120` and `--every 45` so no page goes unread.
  Size the batch to end inside the scene: extra presses run on into choices or menus.
- `--back` then a replay reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `triangle`, then `--back` and
  take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (note: the animated Japanese subtitle logo `〜気持ちセンセーション〜` on the title screen
  and opening FMV is kept Japanese on purpose per D5 — do NOT report that logo);
- Garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending
  mid-sentence, an empty box where text belongs;
- Off-centre boxes, misaligned nameplates, overlapping sprites or text;
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question;
- Name tokens (`[name]`/`[family]`): verify custom or default names render cleanly with proper spacing and no clipping;
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes
- This is a PS1 visual novel / school adventure with map-based free roaming (Town Map, Shimeiin Academy 1F–4F),
  5 minigames (Quiz, Foresight card game, Obstacle Race, Rainbow Peak table hockey, Placement), and an Omake (Extras)
  hub with Side Stories (Gaiden), Graphic Gallery, Photo Studio, GAL's ROOM, Sound Test, Pandora MAX Info & Guides,
  Promo Trailers, and the *Gocha-Chiru!* bonus cartoon.
- Opening boot: `PANDORA.STR` and `CATCHOP.STR` play before the Title screen (takes ~1500 frames idle before Title
  or `start` skips the opening movie once it begins).
- Once per new menu, open entries and back out; read every dialogue page, check choices and map labels.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). If no issues were found, write `None.`
### Notes
Controls and screens learned, for the next playtester.
