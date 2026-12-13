"""Check the checker (Lab 9, A2): run the judge on five answers from a results file and print them for the hand check.

    python -m evals.check_checker evals/results/<file>.json g1 g4 g5 g7 g9           stand-in judge, no key
    python -m evals.check_checker evals/results/<file>.json g1 g4 g5 g7 g9 --live    the real judge (JUDGE_MODEL)

Write your own verdict for each answer BEFORE you look at the judge's column.
"""
import json
import sys

from evals.judge import JUDGE_MODEL, judge, judge_offline

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    live = "--live" in sys.argv
    path, *ids = [a for a in sys.argv[1:] if a != "--live"]
    items = {i["id"]: i for i in json.loads(open(path, encoding="utf-8").read())["items"]}
    grade = judge if live else judge_offline
    print(f"judge: {JUDGE_MODEL if live else 'offline stand-in (evals/judge.py judge_offline)'} · results: {path}\n")
    for i in ids:
        it = items[i]
        score, reason = grade(it["question"], it["sources"], it["answer"])
        print(f"## {i} · {it['question']}\n{it['answer']}\n-> judge {score:.2f}: {reason}\n")
