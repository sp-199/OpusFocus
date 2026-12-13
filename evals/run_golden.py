"""The golden set gate (Lab 9): ask every question in evals/golden.yaml, check every answer, exit 1 below the threshold.

    python -m evals.run_golden            rules path, code checks only: free, no key. This is what CI runs.
    python -m evals.run_golden --live     the model path, then the judge on answers that passed the code checks

Each run writes evals/results/<date>-<time>-<offline|live>.json with every answer and the transcript it came from.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

from src.ask import ask as product_ask
from evals.judge import JUDGE_MODEL, THRESHOLD, judge as live_judge

GOLDEN = Path("evals/golden.yaml")
RESULTS = Path("evals/results")


def score(item: dict, result: dict) -> tuple[bool, list[str]]:
    """The code checks: free, instant, the same every time. Every reason for a failure is kept."""
    why = []
    if result["status"] != item["expect"]:
        why.append(f"expected {item['expect']}, got {result['status']}")
    if item["expect"] == "answered":
        why += [f"did not cite {c}" for c in item.get("must_cite", []) if c not in result["cited"]]
        text = result["text"].lower()
        why += [f"did not mention '{m}'" for m in item.get("must_mention", []) if m.lower() not in text]
        why += [f"mentioned '{m}'" for m in item.get("must_not_mention", []) if m.lower() in text]
        pattern = item.get("must_match")
        if pattern and not re.search(pattern, result["text"]):
            why.append(f"did not match the pattern {pattern}")
    return (not why), why


def passes(item: dict, result: dict, judge=None) -> tuple[bool, list[str], dict | None]:
    ok, why = score(item, result)                      # code first
    verdict = None
    if ok and judge and item["expect"] == "answered":  # the judge only reads what code let through
        points, reason = judge(item["question"], result["sources"], result["text"])
        verdict = {"score": points, "reason": reason}
        if points < THRESHOLD:
            ok, why = False, [f"judge {points:.2f}: {reason}"]
    return ok, why, verdict


def run(live: bool = False) -> dict:
    spec = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))
    rows = []
    for item in spec["items"]:
        result = product_ask(item["question"], item["meeting"], item["user"], live=live)
        ok, why, verdict = passes(item, result, judge=live_judge if live else None)
        rows.append({"id": item["id"], "type": item["type"], "question": item["question"], "pass": ok, "why": why,
                     "status": result["status"], "answer": result["text"], "cited": result["cited"],
                     "sources": result["sources"], "judge": verdict})
        print(f"{'PASS' if ok else 'FAIL'}  {item['id']:<4} {item['type']:<9}  {item['question']}")
        for w in why:
            print(f"        {w}")
    passed = sum(r["pass"] for r in rows)
    report = {"mode": "live" if live else "offline", "passed": passed, "total": len(rows),
              "pass_rate": round(passed / len(rows), 2), "threshold": spec["threshold"],
              "judge_model": JUDGE_MODEL if live else None, "items": rows}
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{datetime.now():%Y-%m-%d-%H%M}-{report['mode']}.json"
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\n{passed}/{len(rows)} passed · pass rate {report['pass_rate']:.2f} · threshold {spec['threshold']}")
    return report


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")          # Georgian questions print on Windows too
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    live = ap.parse_args().live
    if live:
        from src.guard import check_secrets
        check_secrets()
    report = run(live=live)
    sys.exit(0 if report["pass_rate"] >= report["threshold"] else 1)        # the gate
