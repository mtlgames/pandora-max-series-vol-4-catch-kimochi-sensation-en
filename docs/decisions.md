# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D8 are the owner's standing answers, given in the run prompt before work started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-31 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: engine work first; abbreviate only as a flagged last resort |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if there is no official English version |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. Never `gh release create`, never change the repo's visibility |
| D7 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` |
| D8 | 2026-12-31 | Existing saves | use the user's, none | None provided; build the debug tool |
| D9 | 2026-12-31 | English in the opening movie (agent's default under D3 and D5, not asked) | runtime overlay, full re-encode, only the changed blocks | As in Vol. 5: only the 16x16 blocks under text are written again (`tools/mdec.py`, `tools/movie_catchop.py`), so the patch carries no footage. Song credits, the sung lyrics and the name on Hinata's shirt are English; the logo with its Japanese subtitle stays, like the title screen's (D5) |
| D10 | 2026-12-31 | Quiz questions (agent's default, not asked) | literal, replace doubtful trivia, ask the same thing | English asks what the Japanese asks. Kanji, okurigana and wordplay questions are recast to work in English. A false claim is hedged or narrowed ("of these", "in parts of Canada"), never swapped for another fact |
| D11 | 2026-12-31 | Review agent, replaces D7 | codex, claude | `claude:claude-sonnet-5-6`, the harness's setting in the run prompt |
| D12 | 2026-12-31 | Pauses written `……`, `…………` (agent's default, not asked) | as many dots as the Japanese, one "..." | One "..." for each uninterrupted pause, silent pages included. Longer runs were copied from Japanese typesetting, and half the script already had one. Timed pauses (`[w05]...[w05]...`) stay apart. `batches.py check` refuses four dots or more |
| D13 | 2026-12-31 | Name entry (agent's default, not asked) | kana pages kept, Latin page only; four or eight letters | Latin page only, eight letters for each name (the Japanese game takes four). The kana tabs and Japanese-only symbols are gone: the English text draws names with the narrow Latin font (`tools/name_entry.py`, `asm/names.asm`) |
| D14 | 2026-12-31 | Unreadable handwriting on fan postcards `63541_05`, `63541_07`, `63604_04` (agent's default, not asked) | keep the Japanese scribble, leave it blank, write short English from context | Short English written from the staff's caption for each card, since D5 keeps no Japanese. Only `直樹さん` and `MAX` can be read, so the rest is an invention in the spirit of the card, not a translation. `63541_06`'s name seal is the initials NS |
| D15 | 2027-01-01 | Opening card `34892_00` (`某年 2月`, "February of a certain year"): "One February" can be misread as 1 February | change to "February", keep | Keep "One February" in v1.0 |
| D16 | 2027-01-01 | Publishing v1.0 (D6 held it) | n/a | The user asked to publish as is, then clean up: repo public on `mtlgames`, GitHub release v1.0, `clean.py`. Later releases still need the user's say-so |
