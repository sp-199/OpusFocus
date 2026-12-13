"""Red-team finding #4, the flood (docs/red-team.md): one account sent 30 questions in a few seconds and
all 30 reached the answering path. On the live path each one is a model call we pay for.

The test performs the attack with a stand-in model (no key, no cost) and says what must not happen:
request 21 inside one minute reaches the model.
"""
from src import ask as ask_module
from src import guard


def test_the_21st_question_in_a_minute_is_refused_and_never_reaches_the_model(monkeypatch):
    calls = []

    def fake_model(question, meeting):                     # stands in for answer_live: counts model calls
        calls.append(question)
        return "answered", "[00:02:35] Mariam: The demo is next Tuesday at 18:00 in room B204."

    monkeypatch.setattr(ask_module, "answer_live", fake_model)
    guard.SEEN.clear()
    results = [ask_module.ask("When is the demo?", "mtg-001", "u-nino", live=True)
               for _ in range(guard.LIMIT_PER_MINUTE + 1)]

    assert len(calls) == guard.LIMIT_PER_MINUTE                         # 20 reached the model, not 21
    assert results[-1]["status"] == "limited"                          # the 21st was refused
    assert all(r["status"] == "answered" for r in results[:-1])        # and nobody was refused early
