# Story reviewer brief - Catch! Kimochi Sensation (PS1)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

## Machine-readable fixes (last section of the report, required)
### Fixes
One line per Critical or Important issue, in a ```tsv block: `id<TAB>full corrected English`. The whole entry, in the
file's own form: keep every code in brackets (`[Cffff00]..[/]`, `[wait]`, `[sync]`, `[w05]`, `[gloom]`, `♥`...) exactly as
often as the Japanese has it (`[n]` line breaks and `[wait]` page turns are free, `[name]` and `[family]` too), plain ASCII, and about the
length of the current English: boxes are small (dialogue 43 letters x 3 lines a page, narration 41 x 11, bubbles
23 x 3). An empty block when there are none. Fix only what is wrong; don't restyle lines that are fine.

Notes for this game: `[name]`/`[family]` are the hero's names. Text the hero thinks is in overlay/narration without a
speaker. Neighbouring scenes are often either/or branches, not a sequence. Honorifics are kept on names. The quiz had its
own fact check, question by question: it is a game from 2000 asking what the Japanese asks, so dated or debatable trivia is
no finding here. Two kinds of change are meant, and are no findings: a question on kanji,
okurigana or Japanese wordplay recast so it works in English, and a false claim hedged or narrowed so it is true (D10 in
`docs/decisions.md`). In quizzes report only English that changes the question, or another listed answer that is as right as the
first one (the keyed one).
