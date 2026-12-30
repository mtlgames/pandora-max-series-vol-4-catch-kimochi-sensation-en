# Translator brief - Catch! Kimochi Sensation (PS1, 2000)

You translate part of the Japanese script into English for a fan patch. It is a high-school romantic comedy adventure:
an ordinary boy takes on a student council that makes boys serve girls, with a clumsy kunoichi at his side.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself: no subagents, no machine-translation scripts. Read files over ~4 KB with Read and an
explicit offset/limit: shell output and whole-file reads come back cut.

## Read first
All with offset 1, limit 200: 1. `docs/style-reference.md` - voices. 2. `docs/synopsis.md` - who is who, reveals.
3. `glossary.md` - binding names, terms and style rules.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`, in story order; use neighbours for context. Lines that repeat elsewhere
appear once, so a scene may skip; and neighbouring scenes (the number after `s` in the id changes) are often either/or
branches of a choice, not a sequence. Several lines in a row can be one sentence cut by an effect: make the pieces read in
sequence. Consecutive short lines ending a scene are often the player's choices.
- form: dialogue, narration, overlay (thoughts and prompts at the top of the screen), inset/choice (one option each),
  bubble (chibi skit, small box), question then its four answers (**the first answer is the right one**), others by name.
- limit: `43x3` = about 43 letters a line, 3 lines a page. The tool wraps lines itself.

## Codes
- `[n]` is a line break of the Japanese layout. **Leave it out** and write flowing English; use it only where a break
  means something (a list, a heading, a label line above a quote, poems).
- `[wait]` waits for a button and turns the page. Put it at the matching pause, or anywhere a long message needs a new
  page; drop or add as the English needs. Dialogue over 3 lines gets pages by itself.
- `[name]` / `[family]`: the hero's given / family name. Use it where English would, else "he"/"you"; no a/an before it.
- Copy every other code, same number, at the matching word: `[Cffff00]Shizuku[/]` colours a name (when English uses a
  pronoun there, still colour a word: the pronoun or a name), `[w05]` (a pause of so many frames), `[W0008]` (typing
  speed), `[dim]..[/dim]`, the comic marks `[gloom]` (scribble), `[anger]` (angry vein), `[sweat]`, `[tear]` (drops),
  `♥` (as many as the Japanese; `[heart]` is one inside a colour already open). `[sync]` waits for the voice or the
  picture; it does not turn the page, except in bubbles.
- Page room: dialogue, event and room text turns pages by itself. Elsewhere the page must fit: overlay, table_text and
  bubble pages end at `[wait]` (add one if you must); narration has 11 lines for the whole entry, `[wait]` included.
- Bare `；` `◇` `▽` in the Japanese are the same comic marks in the running colour: copy the character.
- Plain ASCII otherwise: straight quotes, `...`, `--`, `~`. No quotation marks around spoken lines unless the Japanese
  has 「」.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. For a big batch write it in one go; then fix lines with Edit.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root until it prints OK. One line:
`python -X utf8 tools/batches.py fit "text" --id ID`. Don't edit anything in `tools/`, `script/`, `glossary.md`.
Glossary errors: reword so the term appears; if the Japanese word truly isn't the term, report it as FALSE HIT and
work around it.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Jokes and
  puns must land in English (no notes). Quiz questions: the right answer must stay right and the wrong ones wrong in
  English; if a question turns on Japanese spelling or wordplay, recast it so it works.
- Keep the speaker audible (style-reference). A line any speaker could have said is a mistake.
- Honorifics stay on names (Ayuri-chan, Ichimatsu-senpai). Name order Western.
- No abbreviations of names or terms. A line that can't fit without losing meaning: keep the meaning, report LONG.
- Narration: third person past. Vary "[name]" with "he"; Japanese repeats the name far more than English would.
- "..." leading or trailing as in the Japanese, one group at a time.

## Report (reply with only this)
Batches done and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`FALSE HIT: term - note`.
