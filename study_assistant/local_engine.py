"""Offline study-set generator.

Works with no network and no API key. It is rule-based, so its output is
simpler than Claude's, but it guarantees the app is always usable.

- Summary: extractive. Sentences are scored by how many frequent content
  words they contain, and the best ones are returned in original order.
- Flashcards: built from definition sentences ("X is ...", "X refers to ...",
  "X: ...") first, then from fill-in-the-blank sentences for key terms.
- Quiz: fill-in-the-blank questions. The correct term is blanked out and the
  distractors are other key terms from the same material.
"""

from __future__ import annotations

import random
import re

from .models import Flashcard, QuizQuestion, StudySet
from .text_utils import content_words, extract_key_terms, split_sentences, tokenize, word_frequencies

MIN_SENTENCE_WORDS = 5
MAX_SUMMARY_SENTENCES = 5
# Example sentences support a point but rarely belong in a summary.
_EXAMPLE_PREFIXES = ("for example", "for instance", "e.g.", "such as")

# "Term is/are/refers to/means definition"
_DEFINITION_VERB = re.compile(
    r"^(?P<term>[A-Z][\w\s\-()/]{1,60}?)\s+"
    r"(?P<verb>is|are|refers to|means|describes|is defined as|are defined as)\s+"
    r"(?P<definition>.{10,})$"
)
# "Term: definition" or "Term - definition"
_DEFINITION_COLON = re.compile(r"^(?P<term>[^:\-–]{2,60}?)\s*[:–-]\s+(?P<definition>.{10,})$")


class LocalEngine:
    """Rule-based generator that needs no external services."""

    name = "local"

    def __init__(self, seed: int | None = None):
        # A seed makes output repeatable, which keeps tests deterministic.
        self._random = random.Random(seed)

    # ------------------------------------------------------------------ public
    def generate(self, text: str, title: str, num_flashcards: int, num_questions: int) -> StudySet:
        sentences = [s for s in split_sentences(text) if len(s.split()) >= 3]
        key_terms = extract_key_terms(text, limit=max(10, num_questions + 3))

        return StudySet(
            title=title,
            summary=self.summarize(sentences, text),
            key_terms=key_terms[:10],
            flashcards=self.make_flashcards(sentences, key_terms, num_flashcards),
            quiz=self.make_quiz(sentences, key_terms, num_questions),
            engine=self.name,
        )

    # ----------------------------------------------------------------- summary
    def summarize(self, sentences: list[str], text: str) -> str:
        """Pick the highest-scoring sentences and keep them in original order."""
        candidates = [
            s for s in sentences
            if len(s.split()) >= MIN_SENTENCE_WORDS and not s.lower().startswith(_EXAMPLE_PREFIXES)
        ]
        if not candidates:
            candidates = sentences
        if not candidates:
            return ""

        freqs = word_frequencies(text)
        top_count = max(freqs.values(), default=1)

        def score(sentence: str) -> float:
            words = tokenize(sentence)
            if not words:
                return 0.0
            total = sum(freqs.get(w, 0) / top_count for w in words)
            # Normalise by length so long sentences don't always win.
            return total / (len(words) ** 0.5)

        count = min(MAX_SUMMARY_SENTENCES, max(3, len(candidates) // 5), len(candidates))

        # Greedy selection with a redundancy penalty: once a sentence is chosen,
        # its words count less, so the summary covers more distinct topics.
        chosen: list[int] = []
        covered: set[str] = set()
        while len(chosen) < count:
            best_index, best_score = -1, -1.0
            for i, sentence in enumerate(candidates):
                if i in chosen:
                    continue
                words = set(content_words(sentence))
                overlap = len(words & covered) / max(len(words), 1)
                value = score(sentence) * (1 - overlap) ** 2
                if i == 0:
                    value *= 1.5  # The opening sentence usually introduces the topic.
                if value > best_score:
                    best_index, best_score = i, value
            chosen.append(best_index)
            covered |= set(content_words(candidates[best_index]))
        return " ".join(candidates[i] for i in sorted(chosen))

    # -------------------------------------------------------------- flashcards
    def make_flashcards(self, sentences: list[str], key_terms: list[str], limit: int) -> list[Flashcard]:
        cards: list[Flashcard] = []
        used_fronts: set[str] = set()

        def add(front: str, back: str) -> None:
            key = front.lower()
            if key not in used_fronts and len(cards) < limit:
                used_fronts.add(key)
                cards.append(Flashcard(front=front, back=back))

        # 1) Definition sentences make the best cards.
        for sentence in sentences:
            definition = self._parse_definition(sentence)
            if definition:
                term, meaning = definition
                add(f"What is {term}?", meaning)

        # 2) Fill the rest with "which term fits this blank" cards.
        for term in key_terms:
            if len(cards) >= limit:
                break
            sentence = self._sentence_with_term(sentences, term)
            if sentence:
                add(f"Fill in the blank: {self._blank_out(sentence, term)}", term)

        return cards

    @staticmethod
    def _parse_definition(sentence: str) -> tuple[str, str] | None:
        sentence = sentence.strip()
        for pattern in (_DEFINITION_VERB, _DEFINITION_COLON):
            match = pattern.match(sentence)
            if match:
                term = match.group("term").strip()
                definition = match.group("definition").strip().rstrip(".")
                # Reject "terms" that are really sentence starters like "This" or "It".
                if term.lower() in {"this", "it", "that", "there", "these", "they", "he", "she"}:
                    return None
                if len(term.split()) > 6:
                    return None
                # "A port number" -> "a port number" so the card reads naturally.
                first, _, rest = term.partition(" ")
                if first.lower() in {"a", "an", "the"} and rest:
                    term = f"{first.lower()} {rest}"
                return term, definition[0].upper() + definition[1:] + "."
        return None

    # -------------------------------------------------------------------- quiz
    def make_quiz(self, sentences: list[str], key_terms: list[str], limit: int) -> list[QuizQuestion]:
        questions: list[QuizQuestion] = []
        used_sentences: set[str] = set()

        for term in key_terms:
            if len(questions) >= limit:
                break
            sentence = self._sentence_with_term(sentences, term, exclude=used_sentences)
            if not sentence:
                continue
            distractors = self._pick_distractors(term, key_terms)
            if len(distractors) < 3:
                continue  # Not enough other terms to make 4 options.

            options = distractors + [term]
            self._random.shuffle(options)
            used_sentences.add(sentence)
            questions.append(
                QuizQuestion(
                    question=f"Which term best completes the statement? \"{self._blank_out(sentence, term)}\"",
                    options=options,
                    answer_index=options.index(term),
                    explanation=f"The original notes say: \"{sentence}\"",
                )
            )
        return questions

    def _pick_distractors(self, term: str, key_terms: list[str]) -> list[str]:
        lowered = term.lower()
        others = [
            t for t in key_terms
            if t.lower() != lowered and t.lower() not in lowered and lowered not in t.lower()
        ]
        self._random.shuffle(others)
        return others[:3]

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _term_pattern(term: str) -> re.Pattern:
        return re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)

    def _sentence_with_term(self, sentences: list[str], term: str, exclude: set[str] | None = None) -> str | None:
        pattern = self._term_pattern(term)
        for sentence in sentences:
            if exclude and sentence in exclude:
                continue
            if len(sentence.split()) >= MIN_SENTENCE_WORDS and pattern.search(sentence):
                return sentence
        return None

    def _blank_out(self, sentence: str, term: str) -> str:
        return self._term_pattern(term).sub("_____", sentence)
