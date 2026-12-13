"""The judge (Lab 9): a second model reads an answer against the transcript and scores it from 0 to 1.

It only reads answers that already passed the code checks. Two judges, same signature:
  judge()           the real one: JUDGE_MODEL through src/llm.py (needs OPENROUTER_API_KEY)
  judge_offline()   a stand-in with no model, for when there is no key: an answer line counts as supported
                    only if its words, after the [hh:mm:ss] Speaker: prefix, appear in the transcript as they are
"""
from __future__ import annotations

import json
import re

JUDGE_MODEL = "anthropic/claude-haiku-5.5"     # a different family from the answering model (google/gemini-3.8-flash)
THRESHOLD = 0.70                               # the course standard; raise it later, never lower it

RUBRIC = """You are grading an answer from OpusFocus, a meeting note taker that answers questions about one meeting transcript.
Question: {question}
Transcript the assistant was given:
{sources}
Answer: {answer}
Is every claim in the answer supported by the transcript? Score from 0 to 1.
Reply with JSON only, like {{"score": 0.0, "reason": "one sentence"}}"""

PREFIX = re.compile(r"^\[\d{2}:\d{2}:\d{2}\]\s+[^:]+:\s*")


def judge(question: str, sources: str, answer: str) -> tuple[float, str]:
    from src.llm import chat
    reply = chat("You are a strict grader.", RUBRIC.format(question=question, sources=sources, answer=answer),
                 model=JUDGE_MODEL, feature="judge", max_tokens=200)
    found = re.search(r"\{.*\}", reply or "", re.S)
    try:
        data = json.loads(found.group(0))
        return float(data["score"]), str(data["reason"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return 0.0, "the judge's reply could not be read"             # no evidence is not a pass


def judge_offline(question: str, sources: str, answer: str) -> tuple[float, str]:
    lines = [l for l in answer.splitlines() if l.strip()]
    if not lines:
        return 0.0, "the answer is empty"
    missing = [l for l in lines if PREFIX.sub("", l).lower() not in sources.lower()]
    score = round(1 - len(missing) / len(lines), 2)
    if not missing:
        return score, "every line of the answer appears in the transcript"
    return score, f"{len(missing)} of {len(lines)} lines are not in the transcript, e.g. {missing[0]!r}"
