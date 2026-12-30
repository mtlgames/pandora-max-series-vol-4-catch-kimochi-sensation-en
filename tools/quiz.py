"""The quiz as the player sees it: every question with its four answers, for review and for a sanity check.

    python -X utf8 tools/quiz.py stats             counts, shared answers
    python -X utf8 tools/quiz.py sheets [--per 90] work/review/quizNN.txt: question, then answers (the first is right)
    python -X utf8 tools/quiz.py check             no question without English, no two answers alike in one question

A question's answers are four pointers; two questions may point at the same answer record (sectors 38952-39038).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = 0xA0C


def first_answer(sector):
    return 0xB04 if sector == 38995 else 0xAD4


def questions():
    """(sector, index, question record, [four answer records or None])"""
    for path in sorted((ROOT / "script").glob("s[0-9]*.json")):
        s = int(path.stem[1:])
        if not 38952 <= s <= 39038:
            continue
        first, at = first_answer(s), {}
        for r in json.loads(path.read_text(encoding="utf-8")):
            for p in r["ptr"]:
                at[p] = r
        for p in sorted(k for k in at if QUESTIONS <= k < first):
            i = (p - QUESTIONS) // 4
            answers = [at.get(first + 16 * i + 4 * j) for j in range(4)]
            if any(answers):  # 38995 lists its questions 40-50 again as 51-61, without answers
                yield s, i, at[p], answers


def stats():
    n = lost = 0
    uses, own = {}, {}
    for s, i, q, answers in questions():
        n += 1
        lost += None in answers
        for a in filter(None, answers):
            uses.setdefault(a["jp"], set()).add((s, i))
            own.setdefault(a["id"], set()).add((s, i))
    print(f"{n} questions, {lost} with a missing answer; answer texts used by 2+ questions: "
          f"{sum(len(v) > 1 for v in uses.values())}, of them one record: {sum(len(v) > 1 for v in own.values())}")


def sheets(per):
    out = ROOT / "work/review"
    out.mkdir(parents=True, exist_ok=True)
    every = list(questions())
    names = []
    for n in range(0, len(every), per):
        text = []
        for s, i, q, answers in every[n:n + per]:
            text.append(f"## {s}/{i}\n>> {q['id']} | {q['jp']}\n   {q['en']}")
            for j, a in enumerate(answers):
                if a:
                    text.append(f">> {a['id']} {'RIGHT' if not j else 'wrong'} | {a['jp']}\n   {a['en']}")
        text.append(f"## END - {len(every[n:n + per])} questions")
        path = out / f"quiz{n // per:02d}.txt"
        path.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
        names.append(path.stem)
    print(" ".join(names))


def check():
    bad = 0
    for s, i, q, answers in questions():
        said = [a["en"].strip().lower() for a in answers if a]
        why = []
        if not q["en"]:
            why.append("no English question")
        if "" in said:
            why.append("answer without English")
        if len(set(said)) != len(said):
            why.append(f"answers alike: {said}")
        if why:
            bad += 1
            print(f"{s}/{i} {q['id']}: {'; '.join(why)}")
    print(f"quiz: {bad} questions with a problem")
    return bool(bad)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stats":
        sys.exit(stats())
    if cmd == "sheets":
        sys.exit(sheets(int(sys.argv[3]) if "--per" in sys.argv else 90))
    if cmd == "check":
        sys.exit(check())
    print(__doc__)
