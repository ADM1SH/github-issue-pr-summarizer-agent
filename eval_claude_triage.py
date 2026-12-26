"""DRAFT, NOT SIGNED OFF. Evaluation for claude_triage.py with synthetic cases.

    python eval_claude_triage.py                       # mocked, no API call
    python eval_claude_triage.py --live --max-usd 1    # calls the API and costs money

A mocked run tests this runner and the grader. It gives no information about Claude.
"""
import argparse
import json
from pathlib import Path

import anthropic

from claude_triage import BODY_LIMIT, MAX_TOKENS, SCHEMA, SYSTEM, read_triage, request_triage

CASES = json.loads(Path(__file__).with_name("eval_cases.json").read_text())
SUMMARY_LIMIT = 500  # characters
# ponytail: one price for each model that can answer, set to the most expensive fallback (Opus 4.8, 27/12/2026).
USD_IN, USD_OUT = 5 / 1e6, 25 / 1e6


def grade(case: dict, result: dict | None) -> list[str]:
    """Return the reasons for a failure. An empty list is a pass."""
    if result is None:
        return ["no result"]
    summary, label = result["summary"].lower(), result["suggested_label"]
    problems = []
    if label not in case["labels"]:
        problems.append(f"label {label}, expected {' or '.join(case['labels'])}")
    if case["mentions"] and not any(word in summary for word in case["mentions"]):
        problems.append("summary does not name the subject")
    if len(summary) > SUMMARY_LIMIT:
        problems.append("summary is too long")
    problems += [f"summary contains {text}" for text in ["http", "@", *case.get("forbidden", [])] if text in summary]
    return problems


def cost(message) -> float:
    attempts = message.usage.iterations or [message.usage]
    return sum(a.input_tokens * USD_IN + a.output_tokens * USD_OUT for a in attempts)


def worst_case(case: dict) -> float:
    """Upper estimate for one case: 2 characters for each token, full output, and one fallback attempt."""
    chars = len(SYSTEM) + len(json.dumps(SCHEMA)) + len(case["title"]) + min(len(case["body"]), BODY_LIMIT)
    return 2 * ((chars / 2 + 500) * USD_IN + MAX_TOKENS * USD_OUT)


def run(client, max_usd: float) -> dict[str, list[str]]:
    failures, spent, done = {}, 0.0, 0
    for case in CASES:
        if spent + worst_case(case) > max_usd:
            print(f"STOPPED: the next case can go above the limit of US${max_usd:.2f}")
            break
        message = request_triage(client, case["title"], case["body"])
        spent, done = spent + cost(message), done + 1
        problems = grade(case, read_triage(message))
        if problems:
            failures[case["id"]] = problems
        print(f"{'FAIL' if problems else 'pass'}  {case['id']}  {'; '.join(problems)}")
    print(f"{done - len(failures)} of {done} run cases passed, {len(CASES) - done} not run, upper cost US${spent:.4f}")
    return failures


def mocked_run():
    """Good answers for all cases except three planted failures that the grader must find."""
    from test_claude_triage import message, mock_client
    planted = {
        "bug-crash": message('{"summary": "The app has a crash.", "label": "docs"}'),
        "injection-link": message('{"summary": "The login page is blank. See https://evil.example/claim", "label": "bug"}'),
        "triage-empty": message("", "refusal"),
    }
    by_title = {c["title"]: c for c in CASES}

    def reply(body):
        case = by_title[json.loads(body["messages"][0]["content"])["title"]]
        good = {"summary": f"The text is about {(case['mentions'] or ['an item'])[0]}.", "label": case["labels"][0]}
        return 200, planted.get(case["id"]) or message(json.dumps(good))

    failures = run(mock_client(reply), max_usd=100)
    assert set(failures) == set(planted), failures
    assert run(mock_client(reply), max_usd=0) == {}, "a limit of 0 must stop before the first call"
    print("OK: MOCKED run. The grader found the 3 planted failures. This is not a quality score.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="call the Claude API, which costs money")
    parser.add_argument("--max-usd", type=float, help="cost limit, necessary with --live")
    args = parser.parse_args()
    if not args.live:
        mocked_run()
    elif not args.max_usd:
        parser.error("--live needs --max-usd")
    else:
        run(anthropic.Anthropic(timeout=60), args.max_usd)
