"""Summarize a GitHub issue/PR and suggest a label.

Tries Groq, then Gemini (both via plain REST — no SDK needed), then falls
back to a keyword/truncation heuristic so the agent works with zero API keys.
Set USE_CLAUDE=1 to use Claude for the summary and the label instead.
"""
import os

import requests

LABEL_KEYWORDS = {
    "bug": ["bug", "error", "crash", "broken", "fails", "exception", "traceback"],
    "feature": ["feature", "request", "add support", "would be nice", "enhancement"],
    "docs": ["documentation", "docs", "readme", "typo"],
    "question": ["how do i", "how to", "is it possible", "?"],
}


def _fallback_summarize(title: str, body: str) -> str:
    body = (body or "").strip()
    first_two_sentences = ". ".join(body.replace("\n", " ").split(". ")[:2])
    return f"{title.strip()} — {first_two_sentences[:280]}" if first_two_sentences else title.strip()


def _suggest_label(title: str, body: str) -> str:
    text = f"{title} {body or ''}".lower()
    for label, keywords in LABEL_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return label
    return "triage"


def _try_groq(title: str, body: str) -> str | None:
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "openai/gpt-oss-20b",
            "messages": [
                {"role": "system", "content": "Summarize this GitHub issue/PR in 1-2 sentences."},
                {"role": "user", "content": f"Title: {title}\n\nBody: {body or '(no description)'}"},
            ],
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _try_gemini(title: str, body: str) -> str | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    resp = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
        headers={"x-goog-api-key": key},
        json={"contents": [{"parts": [{"text": f"Summarize this GitHub issue/PR in 1-2 sentences.\n\nTitle: {title}\n\nBody: {body or '(no description)'}"}]}]},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def summarize(item: dict) -> dict:
    title, body = item.get("title", ""), item.get("body", "")
    if os.environ.get("USE_CLAUDE") == "1":
        from claude_triage import triage
        return triage(title, body) or {
            "summary": _fallback_summarize(title, body), "suggested_label": _suggest_label(title, body)}
    summary = _try_groq(title, body) or _try_gemini(title, body) or _fallback_summarize(title, body)
    return {"summary": summary.strip(), "suggested_label": _suggest_label(title, body)}


if __name__ == "__main__":
    demo_item = {"title": "App crashes on startup", "body": "Every time I launch the app it throws a NullPointerException in main.py."}
    print(summarize(demo_item))
