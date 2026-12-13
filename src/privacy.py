"""What OpusFocus keeps about a user, for how long, and how a user deletes it (Milestone 2, B3).

Kept about a user, always under user_key(user) (a sha256 hash, never the raw id):
  state/highlights.json   their highlights, until they delete them
  logs/answers.jsonl      one line per question asked: hash, meeting id, question, status, cited timestamps
  logs/tools.jsonl        one line per tool call: hash, tool name, arguments, ok or error
Log lines older than RETENTION_DAYS are dropped every time a new line is written (prune()).
logs/usage.jsonl has no user in it (src/llm.py), so there is nothing of the user's to delete there.

A user deletes everything above with:   OPUSFOCUS_USER=<their id> python -m src.forget
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .tooling import user_key

RETENTION_DAYS = 30                       # how long a log line about a user is kept


def log_files() -> list[Path]:
    return [Path(os.environ.get("OPUSFOCUS_ANSWER_LOG", "logs/answers.jsonl")),
            Path(os.environ.get("OPUSFOCUS_TOOL_LOG", "logs/tools.jsonl"))]


def highlights_file() -> Path:
    return Path(os.environ.get("OPUSFOCUS_STATE_DIR", "state")) / "highlights.json"


def _rewrite(path: Path, keep) -> int:
    """Keep only the lines for which keep(line) is true. Returns how many lines were removed."""
    if not path.exists():
        return 0
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    kept = [l for l in lines if keep(json.loads(l))]
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(l + "\n" for l in kept), encoding="utf-8")
    tmp.replace(path)
    return len(lines) - len(kept)


def prune(path: Path, now: datetime | None = None) -> int:
    """Drop log lines older than RETENTION_DAYS."""
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=RETENTION_DAYS)
    return _rewrite(path, lambda line: datetime.fromisoformat(line["ts"]) >= cutoff)


def forget(user: str) -> dict:
    """Delete everything kept about this user: their highlights and every log line with their hash."""
    key = user_key(user)
    removed = {str(p): _rewrite(p, lambda line: line.get("user") != key) for p in log_files()}
    hl = highlights_file()
    store = json.loads(hl.read_text(encoding="utf-8")) if hl.exists() else {}
    removed[str(hl)] = sum(len(v) for v in store.pop(key, {}).values())
    if hl.exists():
        hl.write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")
    return removed
