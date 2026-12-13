# Delegation log · OpusFocus

### Entry 1 · HW1 features and Design Review draft
- **Task:** the three HW1 features, `evals/golden.yaml`, `evals/run_golden.py`, decision records and a first draft of every section of `docs/DESIGN-REVIEW.md`.
- **Delegated to:** Claude (agent), with the course repo and our capstone idea as context. Rung 3.
- **Came back wrong:** missed a "Name, can you…" action item (regex anchored to line start); a CLI test expected 2 search hits where 3 is correct; live model runs could not be done by the agent (left as RUN_ME, then run by KurdGela).
- **Caught by:** running the features on the sample meeting, `pytest`, the golden set.
- **Decision:** merged after each owner reviewed their own section and folder; every member checked the Design Review.

### Entry · Milestone 2 (Lab 9 gate and Lab 10 red team)
- **Task:** `src/ask.py` (questions about a meeting, rules path and model path), `src/guard.py`, the ten-question golden set and gate in CI, the judge, `evals/red_team.py`, the flood test and fix, `src/privacy.py` and `src/forget.py`, and a first draft of `docs/red-team.md` and `docs/audit.md`.
- **Delegated to:** Claude (agent), with the Lab 9 and Lab 10 folders and our repo as context. Rung 3.
- **Came back wrong:** the first golden file did not parse (a colon inside a `why` line); the first red-team flood count was 18, not 30, because earlier attempts in the same run used up part of u-nino's minute.
- **Caught by:** running the gate and the red-team script, and `pytest` before each push.
- **Decision:** merged through pull requests from our own accounts; the five verdicts in A2 and the defender answers were checked by KurdGela before the audit was merged.
