"""Smoke test: Claude triage request, results and failures, with the HTTP layer mocked. Run: python test_claude_triage.py"""
import json
import os
from unittest.mock import patch

import anthropic
import httpx2

import summarizer
from claude_triage import BODY_LIMIT, LABELS, triage


def mock_client(reply, sent=None):
    """A real SDK client whose transport calls reply(request_body) -> (status, json)."""
    def handler(request):
        body = json.loads(request.content)
        if sent is not None:
            sent.append((request, body))
        status, payload = reply(body)
        return httpx2.Response(status, json=payload)
    return anthropic.Anthropic(api_key="test-key", max_retries=0, http_client=anthropic.DefaultHttpxClient(
        transport=httpx2.MockTransport(handler)))


def message(text, stop_reason="end_turn"):
    return {"id": "msg_test", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
            "content": [{"type": "text", "text": text}] if text else [], "stop_reason": stop_reason,
            "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 5}}


def demo():
    good = json.dumps({"summary": "The app crashes on startup.", "label": "bug"})
    sent = []
    client = mock_client(lambda _: (200, message(good)), sent)
    assert triage("t", "x" * (BODY_LIMIT + 1), client) == {
        "summary": "The app crashes on startup.", "suggested_label": "bug"}
    assert triage("t", None, client)

    request, body = sent[0]
    assert request.headers["anthropic-beta"] == "server-side-fallback-2026-07-01"
    assert body["fallbacks"] == "default" and body["output_config"]["effort"] == "low"
    assert body["output_config"]["format"]["schema"]["properties"]["label"]["enum"] == LABELS
    assert len(json.loads(body["messages"][0]["content"])["body"]) == BODY_LIMIT

    # No usable result: refusal, truncation, schema failure, empty summary, unknown label.
    for text, stop in [("", "refusal"), (good[:20], "max_tokens"), (good, "schema_enforcement_failed"),
                       ('{"summary": " ", "label": "bug"}', "end_turn"),
                       ('{"summary": "x", "label": "urgent"}', "end_turn"), ("[]", "end_turn")]:
        assert triage("t", "b", mock_client(lambda _: (200, message(text, stop)))) is None, (text, stop)

    # Temporary errors give None. Setup errors stop the run.
    error = {"type": "error", "error": {"type": "api_error", "message": "test"}}
    for status in (429, 500, 529):
        assert triage("t", "b", mock_client(lambda _: (status, error))) is None, status
    for status in (400, 401, 403, 404):
        try:
            triage("t", "b", mock_client(lambda _: (status, error)))
        except anthropic.APIStatusError as exc:
            assert exc.status_code == status
        else:
            raise AssertionError(f"HTTP {status} must stop the run")

    # USE_CLAUDE selects the path, and a missing result uses the keyword rules.
    item = {"title": "App crashes", "body": "It throws an exception."}
    with patch("claude_triage.triage", return_value=None) as call:
        with patch.dict(os.environ, {"USE_CLAUDE": "1", "GROQ_API_KEY": "k"}), patch("summarizer.requests.post") as post:
            assert summarizer.summarize(item)["suggested_label"] == "bug"
            assert call.called and not post.called, "issue text must not go to a second provider"
        call.reset_mock()
        with patch.dict(os.environ, {}, clear=True):
            summarizer.summarize(item)
            assert not call.called, "Claude must stay off by default"
    print("OK: Claude triage handles results, refusals, and errors, and is off by default")


if __name__ == "__main__":
    demo()
