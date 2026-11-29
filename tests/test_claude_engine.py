import json
from types import SimpleNamespace

import pytest

from study_assistant.claude_engine import (
    ClaudeEngine,
    ClaudeEngineError,
    build_study_set,
    parse_json_response,
)

VALID = {
    "summary": "TCP is reliable and UDP is not.",
    "key_terms": ["TCP", "UDP"],
    "flashcards": [{"front": "What is TCP?", "back": "A reliable protocol."}],
    "quiz": [
        {"question": "Which is connectionless?", "options": ["TCP", "UDP", "HTTP", "FTP"],
         "answer_index": 1, "explanation": "UDP has no handshake."}
    ],
}


class FakeMessages:
    def __init__(self, text=None, error=None):
        self.text, self.error, self.calls = text, error, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.text)])


def engine_with(text=None, error=None):
    client = SimpleNamespace(messages=FakeMessages(text, error))
    return ClaudeEngine(api_key="", model="test-model", client=client), client


def test_generate_parses_valid_response():
    engine, client = engine_with(json.dumps(VALID))
    study_set = engine.generate("notes " * 20, "Title", 8, 5)
    assert study_set.engine == "claude"
    assert study_set.quiz[0].correct_option == "UDP"
    call = client.messages.calls[0]
    assert call["model"] == "test-model"
    assert "8 flashcards and 5 quiz questions" in call["messages"][0]["content"]


def test_parse_handles_code_fences_and_preamble():
    raw = "Here you go:\n```json\n" + json.dumps(VALID) + "\n```"
    assert parse_json_response(raw)["summary"] == VALID["summary"]


@pytest.mark.parametrize("raw", ["", "   ", "no json here", "{not valid json}", "[1, 2]"])
def test_parse_rejects_bad_responses(raw):
    with pytest.raises(ClaudeEngineError):
        parse_json_response(raw)


def test_api_errors_become_engine_errors():
    engine, _ = engine_with(error=ConnectionError("network down"))
    with pytest.raises(ClaudeEngineError, match="network down"):
        engine.generate("notes", "Title", 5, 5)


def test_invalid_quiz_items_are_dropped():
    data = dict(VALID)
    data["quiz"] = [
        {"question": "Only 3 options", "options": ["a", "b", "c"], "answer_index": 0},
        {"question": "Bad index", "options": ["a", "b", "c", "d"], "answer_index": 9},
        {"question": "Duplicate options", "options": ["a", "a", "b", "c"], "answer_index": 0},
        VALID["quiz"][0],
    ]
    study_set = build_study_set(data, "T", 5, 5)
    assert len(study_set.quiz) == 1


def test_counts_are_capped():
    data = dict(VALID)
    data["flashcards"] = [{"front": f"Q{i}", "back": f"A{i}"} for i in range(10)]
    assert len(build_study_set(data, "T", 3, 5).flashcards) == 3


def test_missing_summary_raises():
    with pytest.raises(ClaudeEngineError):
        build_study_set({"flashcards": VALID["flashcards"]}, "T", 5, 5)


def test_no_usable_items_raises():
    with pytest.raises(ClaudeEngineError):
        build_study_set({"summary": "x", "flashcards": [], "quiz": []}, "T", 5, 5)


def test_requires_api_key_without_client():
    with pytest.raises(ValueError):
        ClaudeEngine(api_key="", model="m")
