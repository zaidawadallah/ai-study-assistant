"""Study-set generator that uses Anthropic's Claude API."""

from __future__ import annotations

import json
import re

from .models import Flashcard, QuizQuestion, StudySet

SYSTEM_PROMPT = (
    "You are a study assistant for college students. You turn course notes into "
    "accurate study materials. Only use facts that appear in the notes. "
    "Reply with a single JSON object and nothing else."
)

USER_PROMPT_TEMPLATE = """Create study materials from the course notes below.

Return JSON with exactly this shape:
{{
  "summary": "3-5 sentence summary of the notes",
  "key_terms": ["term", "..."],
  "flashcards": [{{"front": "question", "back": "answer"}}],
  "quiz": [{{"question": "...", "options": ["A", "B", "C", "D"], "answer_index": 0, "explanation": "why the answer is correct"}}]
}}

Rules:
- Exactly {num_flashcards} flashcards and {num_questions} quiz questions.
- Every quiz question has exactly 4 options and one correct answer.
- answer_index is the 0-based index of the correct option. Vary its position.
- Up to 10 key terms.

<notes>
{text}
</notes>"""


class ClaudeEngineError(RuntimeError):
    """Raised when the Claude API call fails or returns unusable data."""


class ClaudeEngine:
    """Generates study sets by calling Claude."""

    name = "claude"

    def __init__(self, api_key: str, model: str, timeout: float = 60.0, client=None):
        if not api_key and client is None:
            raise ValueError("An Anthropic API key is required for ClaudeEngine.")
        self.model = model
        if client is not None:
            self._client = client  # Injected in tests.
        else:
            import anthropic  # Imported lazily so the app runs without the SDK.

            self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout)

    def generate(self, text: str, title: str, num_flashcards: int, num_questions: int) -> StudySet:
        prompt = USER_PROMPT_TEMPLATE.format(
            text=text, num_flashcards=num_flashcards, num_questions=num_questions
        )
        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:  # Network errors, auth errors, rate limits, etc.
            raise ClaudeEngineError(f"Claude API request failed: {exc}") from exc

        raw_text = "".join(
            getattr(block, "text", "") for block in getattr(response, "content", [])
        )
        data = parse_json_response(raw_text)
        return build_study_set(data, title, num_flashcards, num_questions)


def parse_json_response(raw_text: str) -> dict:
    """Extract the JSON object from Claude's reply.

    Claude is asked for bare JSON, but this also handles replies wrapped in
    ```json fences or with a sentence before the object.
    """
    if not raw_text or not raw_text.strip():
        raise ClaudeEngineError("Claude returned an empty response.")

    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw_text, re.DOTALL)
    candidate = fenced.group(1) if fenced else raw_text
    start, end = candidate.find("{"), candidate.rfind("}")
    if start == -1 or end <= start:
        raise ClaudeEngineError("Claude's response did not contain a JSON object.")
    try:
        data = json.loads(candidate[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ClaudeEngineError(f"Claude returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ClaudeEngineError("Claude's JSON was not an object.")
    return data


def build_study_set(data: dict, title: str, num_flashcards: int, num_questions: int) -> StudySet:
    """Validate parsed JSON and turn it into a StudySet.

    Malformed individual items are dropped rather than failing the whole set.
    If nothing usable remains, ClaudeEngineError is raised so the caller can
    fall back to the offline engine.
    """
    summary = str(data.get("summary", "")).strip()
    if not summary:
        raise ClaudeEngineError("Claude's response had no summary.")

    key_terms = [str(t).strip() for t in data.get("key_terms", []) if str(t).strip()][:10]

    flashcards: list[Flashcard] = []
    for item in data.get("flashcards", []) or []:
        if isinstance(item, dict):
            front, back = str(item.get("front", "")).strip(), str(item.get("back", "")).strip()
            if front and back:
                flashcards.append(Flashcard(front=front, back=back))

    quiz: list[QuizQuestion] = []
    for item in data.get("quiz", []) or []:
        question = _parse_quiz_item(item)
        if question:
            quiz.append(question)

    if not flashcards and not quiz:
        raise ClaudeEngineError("Claude's response had no usable flashcards or quiz questions.")

    return StudySet(
        title=title,
        summary=summary,
        key_terms=key_terms,
        flashcards=flashcards[:num_flashcards],
        quiz=quiz[:num_questions],
        engine=ClaudeEngine.name,
    )


def _parse_quiz_item(item) -> QuizQuestion | None:
    if not isinstance(item, dict):
        return None
    question = str(item.get("question", "")).strip()
    options = item.get("options")
    if not question or not isinstance(options, list) or len(options) != 4:
        return None
    options = [str(o).strip() for o in options]
    if any(not o for o in options) or len(set(options)) != 4:
        return None
    try:
        answer_index = int(item.get("answer_index"))
    except (TypeError, ValueError):
        return None
    if not 0 <= answer_index < 4:
        return None
    return QuizQuestion(
        question=question,
        options=options,
        answer_index=answer_index,
        explanation=str(item.get("explanation", "")).strip(),
    )
