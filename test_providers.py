"""Smoke test: provider requests use live model IDs and keep keys out of URLs. No network. Run: python test_providers.py"""
import os
from unittest.mock import patch

import summarizer


def demo():
    with patch.dict(os.environ, {"GROQ_API_KEY": "test-key", "GEMINI_API_KEY": "test-key"}), \
            patch("summarizer.requests.post") as post:
        summarizer._try_groq("t", "b")
        assert post.call_args.kwargs["json"]["model"] == "openai/gpt-oss-20b"

        summarizer._try_gemini("t", "b")
        url = post.call_args.args[0]
        assert "gemini-3.5-flash-lite:generateContent" in url, url
        assert "test-key" not in url, "the key must not be in the URL, because request errors print it"
        assert post.call_args.kwargs["headers"]["x-goog-api-key"] == "test-key"
    print("OK: provider requests use live models and keep keys out of URLs")


if __name__ == "__main__":
    demo()
