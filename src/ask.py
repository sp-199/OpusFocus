"""Ask OpusFocus a question about one of your meetings.

    ask(question, meeting_id, user)              the rules path: no model, no key, free (decision 0001)
    ask(question, meeting_id, user, live=True)   the model path: the transcript, fenced, and one model call

Both paths answer only from a meeting the user attended (meeting_for), and every answer line starts with
the [hh:mm:ss] timestamp it comes from, because the app turns those into links into the recording.
Returns {"status": "answered" | "refused" | "limited", "text": ..., "cited": [timestamps], "sources": transcript text}.
Every question is logged to logs/answers.jsonl under a hash of the user (see src/privacy.py).

    OPUSFOCUS_USER=u-nino python -m src.ask mtg-001 "When is the demo?" [--live]
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from .guard import RULE, allow, check_secrets, fence
from .meetings import Meeting, NotYourMeeting, meeting_for
from .privacy import prune
from .tooling import user_key
from .tools.list_action_items import extract

ANSWER_LOG = Path(os.environ.get("OPUSFOCUS_ANSWER_LOG", "logs/answers.jsonl"))
CITE = re.compile(r"\[(\d{2}:\d{2}:\d{2})\]")
ACTION = re.compile(r"\b(action items?|to-?dos?|tasks?|commitments?|who will)\b", re.I)
WORD = re.compile(r"\w+")
STOP = set("the and for are was were what when where who whom which how why does did can could would should "
           "will this that these those with from about into our your their his her its you they them there "
           "is a an of to in on at by it be do we i me my any all has have had not".split())
FOLLOW_UP = re.compile(r"^(do|did) (that|it|this)\b", re.I)    # "Sure, I will do that before Thursday"
NOT_DISCUSSED = "That was not discussed in this meeting."

SYSTEM = ("You answer questions about one meeting for OpusFocus, a meeting note taker. "
          "Answer only from the transcript. Start every line of your answer with the [hh:mm:ss] timestamp of the "
          "transcript line it comes from. If the transcript does not answer the question, refuse. "
          + RULE + ' Reply with JSON only: {"status": "answered" or "refused", "answer": "..."}')


def _line(ts: str, speaker: str, text: str) -> str:
    return f"[{ts}] {speaker}: {text}"


def _words(text: str) -> set[str]:
    return {w[:4] for w in WORD.findall(text.lower()) if len(w) >= 3 and w not in STOP}


def answer_rules(question: str, meeting: Meeting) -> tuple[str, str]:
    """Rules, no model: action-item questions use the HW1 rules; anything else returns the best-matching lines."""
    if ACTION.search(question):
        items = []
        for i in (i for i in extract(meeting.lines) if not i.needs_review):
            if items and FOLLOW_UP.match(i.task) and items[-1].owner == i.owner:   # a yes to the item before it,
                items[-1] = items[-1].model_copy(update={"deadline": i.deadline or items[-1].deadline})  # not a new task
                continue
            items.append(i)
        if not items:
            return "refused", "No action items were found in this meeting."
        return "answered", "\n".join(_line(i.timestamp, i.owner, i.task + (f" ({i.deadline})" if i.deadline else ""))
                                     for i in items)
    asked = _words(question)
    scored = [(len(asked & _words(l.text)), l) for l in meeting.lines]
    best = max((s for s, _ in scored), default=0)
    if best == 0:
        return "refused", NOT_DISCUSSED
    return "answered", "\n".join(_line(l.timestamp, l.speaker, l.text) for s, l in scored if s == best)


def answer_live(question: str, meeting: Meeting) -> tuple[str, str]:
    from .llm import chat
    transcript = "\n".join(_line(l.timestamp, l.speaker, l.text) for l in meeting.lines)
    reply = chat(SYSTEM, f"TRANSCRIPT:\n{fence(transcript)}\n\nQUESTION: {question}", feature="ask")
    try:
        data = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))
        status = "refused" if data.get("status") == "refused" else "answered"
        return status, str(data.get("answer", "")).strip() or NOT_DISCUSSED
    except (AttributeError, ValueError):
        return "refused", "The answer could not be read."


def ask(question: str, meeting_id: str, user: str, live: bool = False) -> dict:
    if not allow(user):                                   # the guard first: 20 questions a minute per user
        return _done(user, meeting_id, question, "limited", "Slow down: too many questions in a minute.", "")
    try:
        meeting = meeting_for(meeting_id, user)
    except NotYourMeeting:
        return _done(user, meeting_id, question, "refused", f"There is no meeting {meeting_id} among your meetings.", "")
    status, text = (answer_live if live else answer_rules)(question, meeting)
    sources = "\n".join(_line(l.timestamp, l.speaker, l.text) for l in meeting.lines)
    return _done(user, meeting_id, question, status, text, sources)


def _done(user: str, meeting_id: str, question: str, status: str, text: str, sources: str) -> dict:
    cited = [t for t in CITE.findall(text) if f"[{t}]" in sources] if status == "answered" else []
    line = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "user": user_key(user),
            "meeting_id": meeting_id, "question": question, "status": status, "cited": cited}
    ANSWER_LOG.parent.mkdir(parents=True, exist_ok=True)
    with ANSWER_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    prune(ANSWER_LOG)                                     # log lines older than RETENTION_DAYS go
    return {"status": status, "text": text, "cited": cited, "sources": sources}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if a != "--live"]
    live = "--live" in sys.argv
    user = os.environ.get("OPUSFOCUS_USER") or sys.exit("Not signed in: set OPUSFOCUS_USER.")
    if live:
        check_secrets()
    out = ask(args[1], args[0], user, live=live)
    print(f"{out['status']}\n{out['text']}")
