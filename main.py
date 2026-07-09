"""Fetch new issues/PRs for a repo, summarize + suggest a label for each.

Dry-run by default (just prints). Pass --post to actually comment + label on
GitHub (requires GITHUB_TOKEN with write access) — posting is a visible,
hard-to-reverse action, so it's opt-in, never automatic.

Usage:
    python main.py owner/repo [--since-hours 24] [--post]
"""
import argparse
import json
import os

from github_client import add_labels, fetch_recent_issues, post_comment
from summarizer import summarize

STATE_FILE = ".last_run.json"


def _since_iso(repo: str, since_hours: int | None) -> str:
    from datetime import datetime, timedelta, timezone
    if since_hours is not None:
        return (datetime.now(timezone.utc) - timedelta(hours=since_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            state = json.load(f)
        if repo in state:
            return state[repo]
    return (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _save_run(repo: str):
    from datetime import datetime, timezone
    state = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            state = json.load(f)
    state[repo] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def run(repo: str, since_hours: int | None, post: bool):
    since = _since_iso(repo, since_hours)
    items = fetch_recent_issues(repo, since)
    print(f"{len(items)} updated issue(s)/PR(s) on {repo} since {since}\n")

    for item in items:
        kind = "PR" if "pull_request" in item else "Issue"
        result = summarize(item)
        print(f"[{kind}] #{item['number']} {item['title']}")
        print(f"  Summary: {result['summary']}")
        print(f"  Suggested label: {result['suggested_label']}")

        if post:
            comment = f"**Auto-summary:** {result['summary']}\n\n_Suggested label: `{result['suggested_label']}`_"
            post_comment(repo, item["number"], comment)
            add_labels(repo, item["number"], [result["suggested_label"]])
            print("  -> posted comment + label")
        print()

    _save_run(repo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", help="owner/repo")
    parser.add_argument("--since-hours", type=int, default=None)
    parser.add_argument("--post", action="store_true", help="actually post comment+label to GitHub (needs GITHUB_TOKEN)")
    args = parser.parse_args()
    run(args.repo, args.since_hours, args.post)
