from study_assistant.claude_engine import ClaudeEngineError
from study_assistant.local_engine import LocalEngine
from study_assistant.models import StudySet
from study_assistant.service import FALLBACK_NOTICE, StudyService


class StubClaude:
    name = "claude"

    def __init__(self, fail=False):
        self.fail, self.calls = fail, 0

    def generate(self, text, title, num_flashcards, num_questions):
        self.calls += 1
        if self.fail:
            raise ClaudeEngineError("boom")
        return StudySet(title=title, summary="from claude", engine="claude")


def test_uses_local_when_no_claude(sample_notes):
    service = StudyService(local_engine=LocalEngine(seed=1))
    assert service.active_engine_name == "local"
    assert service.generate(sample_notes, "T", 5, 5).engine == "local"


def test_prefers_claude_when_configured(sample_notes):
    service = StudyService(claude_engine=StubClaude())
    assert service.active_engine_name == "claude"
    assert service.generate(sample_notes, "T", 5, 5).summary == "from claude"


def test_falls_back_to_local_on_error(sample_notes):
    claude = StubClaude(fail=True)
    service = StudyService(claude_engine=claude, local_engine=LocalEngine(seed=1))
    result = service.generate(sample_notes, "T", 5, 5)
    assert claude.calls == 1
    assert result.engine == "local"
    assert result.notice == FALLBACK_NOTICE


def test_prefer_local_skips_claude(sample_notes):
    claude = StubClaude()
    service = StudyService(claude_engine=claude)
    assert service.generate(sample_notes, "T", 5, 5, prefer="local").engine == "local"
    assert claude.calls == 0


def test_from_config_without_key():
    assert StudyService.from_config({"ANTHROPIC_API_KEY": ""}).claude_engine is None
