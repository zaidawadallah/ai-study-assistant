"""Small, dependency-free text-processing helpers used by the offline engine."""

from __future__ import annotations

import re
from collections import Counter

STOP_WORDS = frozenset(
    """
    a about above after again against all also am an and any are as at be because
    been before being below between both but by can could did do does doing down
    during each few for from further had has have having he her here hers herself
    him himself his how i if in into is it its itself just me more most my myself
    no nor not now of off on once only or other our ours ourselves out over own
    same she should so some such than that the their theirs them themselves then
    there these they this those through to too under until up very was we were
    what when where which while who whom why will with would you your yours
    yourself yourselves one two three many much may might must used use uses using
    like called known often usually example examples e.g i.e etc however therefore
    thus also within without upon via per vs
    """.split()
)

# Common verbs/filler that score high on frequency but make poor "key terms".
GENERIC_WORDS = frozenset(
    """
    provide provides provided prevent prevents prevented include includes included
    make makes made run runs sent send sends get gets give gives take takes grow
    grows shrink shrinks detect detects detected allow allows allowed need needs
    help helps show shows lecture chapter section notes page important based
    different specific various another every first second new
    """.split()
)

# Splits after ., ! or ? followed by whitespace and an uppercase letter/digit/quote.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9'\-]*")
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def is_heading(line: str) -> bool:
    """Guess whether a line is a heading (short, no ending punctuation)."""
    line = line.strip()
    return bool(line) and line[-1] not in ".!?" and len(line.split()) <= 10


def split_sentences(text: str, skip_headings: bool = True) -> list[str]:
    """Split text into sentences.

    Each non-empty line is treated as its own block first, so bullet points and
    headings in notes don't get merged into one huge sentence. Headings such as
    "Lecture 5: The Transport Layer" are skipped by default because they are
    titles, not facts.
    """
    sentences: list[str] = []
    for line in text.splitlines():
        line = _BULLET.sub("", line).strip()
        if not line or (skip_headings and is_heading(line)):
            continue
        for part in _SENTENCE_BOUNDARY.split(line):
            part = normalize_whitespace(part)
            if part:
                sentences.append(part)
    return sentences


def tokenize(text: str) -> list[str]:
    """Return lowercase word tokens."""
    return [match.group(0).lower().strip("'-") for match in _WORD.finditer(text)]


def content_words(text: str) -> list[str]:
    """Tokens with stop words and very short words removed."""
    return [w for w in tokenize(text) if w not in STOP_WORDS and w not in GENERIC_WORDS and len(w) > 2]


def word_frequencies(text: str) -> Counter:
    """Count content words in the text."""
    return Counter(content_words(text))


def extract_key_terms(text: str, limit: int = 10) -> list[str]:
    """Return the most important terms in the text.

    Scores single words by frequency and two-word phrases (bigrams of content
    words that appear together at least twice). Phrases get a bonus because
    "binary search tree" is more useful to a student than "tree".
    """
    if limit <= 0:
        return []

    freqs = word_frequencies(text)
    scores: Counter = Counter()

    for word, count in freqs.items():
        scores[word] = count

    for sentence in split_sentences(text):
        words = tokenize(sentence)
        for first, second in zip(words, words[1:]):
            if first in STOP_WORDS or second in STOP_WORDS:
                continue
            if first in GENERIC_WORDS or second in GENERIC_WORDS:
                continue
            if len(first) <= 2 or len(second) <= 2:
                continue
            scores[f"{first} {second}"] += 1

    # Keep bigrams only if they repeat; give them a bonus.
    for term in list(scores):
        if " " in term:
            if scores[term] < 2:
                del scores[term]
            else:
                scores[term] = scores[term] * 2

    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))

    selected: list[str] = []
    for term, _score in ranked:
        # Skip a single word if it's already part of a chosen phrase, and vice versa.
        if any(term in chosen.split() or chosen in term.split() for chosen in selected):
            continue
        selected.append(term)
        if len(selected) >= limit:
            break
    return [_original_casing(text, term) for term in selected]


def _original_casing(text: str, term: str) -> str:
    """Return the term as it is most often written in the text (e.g. "TCP")."""
    pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
    forms = Counter(match.group(0) for match in pattern.finditer(text))
    if not forms:
        return term
    # Prefer the most common form; break ties in favour of lowercase so a word
    # that is capitalised only at the start of a sentence stays lowercase.
    return max(forms.items(), key=lambda item: (item[1], item[0].islower()))[0]
