"""Thin wrapper over the GitHub REST API: fetch recent issues/PRs, optionally
post a comment or labels. Works unauthenticated (60 req/hr) for public repos;
set GITHUB_TOKEN for higher limits and for posting."""
import os

import requests

API = "https://api.github.com"


def _headers() -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_recent_issues(repo: str, since_iso: str) -> list[dict]:
    """repo is 'owner/name'. Returns both issues and PRs (GitHub's issues
    endpoint includes PRs, distinguished by the 'pull_request' key)."""
    resp = requests.get(
        f"{API}/repos/{repo}/issues",
        params={"state": "all", "since": since_iso, "per_page": 30, "sort": "updated"},
        headers=_headers(),
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def post_comment(repo: str, number: int, body: str) -> dict:
    resp = requests.post(
        f"{API}/repos/{repo}/issues/{number}/comments",
        json={"body": body},
        headers=_headers(),
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def add_labels(repo: str, number: int, labels: list[str]) -> dict:
    resp = requests.post(
        f"{API}/repos/{repo}/issues/{number}/labels",
        json={"labels": labels},
        headers=_headers(),
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    for item in fetch_recent_issues("anthropics/claude-code", "2024-01-01T00:00:00Z")[:5]:
        kind = "PR" if "pull_request" in item else "Issue"
        print(f"[{kind}] #{item['number']} {item['title']}")
