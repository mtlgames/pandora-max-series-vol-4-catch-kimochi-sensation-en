# Quiz reviewer brief - Catch! Kimochi Sensation (PS1)

You review one file of quiz questions of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The report is your final message; the controller saves it.

Input: each question as `## sector/number`, then `>> id | JP` / `EN`, then its four answers in the game's order: the
first is the RIGHT one (the game shuffles them on screen). Read ALL of it, in passes, until `## END - N questions`;
state N in your report. `glossary.md` has names and rulings.

Why this file exists: identical Japanese texts were translated once and shared, so an answer can fit one question and
be wrong in another (タイ is Thailand here and sea bream there). Every row here has its own id and can differ.

## Judge, question by question
- The question makes sense in English and the RIGHT answer is right for the English question.
- Each wrong answer is wrong for the English question, belongs in the same set (all countries, all fish, all numbers
  with the same unit) and fits the question's grammar.
- The question or the look of the answers doesn't give the right answer away, and no two answers mean the same.
- Mistranslations; titles and names people know in English use the known English form.
- A question that turned on kanji or Japanese wordplay may be recast: accept it when it works as a quiz question.
- Facts the original got wrong stay, unless the English makes them absurd.

## Report
### Issues
#### Critical (right answer wrong, or a wrong answer also right)
#### Important (mistranslation, answer that belongs to another question's sense, giveaway)
#### Minor (style)
Each: `sector/number id - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
### Fixes
One line per Critical or Important issue, in a ```tsv block: `id<TAB>full corrected English` (a real tab). Plain ASCII;
`[n]` line breaks are free; other bracket codes stay. Answers must fit one line of about 38 letters, questions 4 lines
of about 38. An empty block when there are none.
