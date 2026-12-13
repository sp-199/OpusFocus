"""B3: what we keep about a user goes when they ask, and old log lines go by themselves."""
import json
from datetime import datetime, timedelta, timezone

from src.act import call_tool
from src.ask import ANSWER_LOG, ask
from src.privacy import RETENTION_DAYS, forget, highlights_file, log_files, prune
from src.tooling import tools_for, user_key


def _lines(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def test_forget_removes_the_users_highlights_and_log_lines_and_nobody_elses():
    ask("When is the demo?", "mtg-001", "u-nino")
    ask("When is the demo?", "mtg-003", "u-ana")
    for user in ("u-nino", "u-ana"):
        call_tool({"name": "add_highlight", "arguments": json.dumps(
            {"meeting_id": "mtg-003", "timestamp": "00:00:41", "note": "see you Tuesday"})}, tools_for(user), user)

    forget("u-nino")

    nino, ana = user_key("u-nino"), user_key("u-ana")
    for path in log_files():
        users = {l["user"] for l in _lines(path)}
        assert nino not in users and ana in users
    store = json.loads(highlights_file().read_text(encoding="utf-8"))
    assert nino not in store and ana in store


def test_log_lines_older_than_the_retention_period_are_dropped():
    ask("When is the demo?", "mtg-001", "u-nino")
    later = datetime.now(timezone.utc) + timedelta(days=RETENTION_DAYS + 1)
    prune(ANSWER_LOG, now=later)
    assert _lines(ANSWER_LOG) == []
