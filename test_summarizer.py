"""Smoke test: keyword-fallback summarizer picks sane labels with no API key set. Run: python test_summarizer.py"""
import os

from summarizer import summarize


def demo():
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(key, None)  # force the no-API-key fallback path

    bug = summarize({"title": "App crashes on startup", "body": "It throws an exception every time I launch it."})
    feature = summarize({"title": "Add dark mode", "body": "It would be nice to have a dark mode option."})
    question = summarize({"title": "How do I configure logging?", "body": "Is it possible to set the log level?"})

    assert bug["suggested_label"] == "bug", bug
    assert feature["suggested_label"] == "feature", feature
    assert question["suggested_label"] == "question", question
    assert bug["summary"] and feature["summary"] and question["summary"]
    print("OK: fallback summarizer produces sane summaries + labels")


if __name__ == "__main__":
    demo()
