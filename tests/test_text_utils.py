from study_assistant.text_utils import (
    content_words,
    extract_key_terms,
    is_heading,
    split_sentences,
    tokenize,
)


def test_split_sentences_handles_lines_and_punctuation():
    text = "First idea here. Second idea here!\n- A bullet point that ends.\n"
    assert split_sentences(text) == ["First idea here.", "Second idea here!", "A bullet point that ends."]


def test_split_sentences_skips_headings():
    text = "Lecture 5: The Transport Layer\nTCP is reliable."
    assert split_sentences(text) == ["TCP is reliable."]


def test_is_heading():
    assert is_heading("Chapter 3 Overview")
    assert not is_heading("This is a full sentence.")
    assert not is_heading("")


def test_tokenize_lowercases_words():
    assert tokenize("TCP and UDP's ports") == ["tcp", "and", "udp's", "ports"]


def test_content_words_removes_stop_words():
    assert content_words("The protocol is used by the network") == ["protocol", "network"]


def test_key_terms_prefers_repeated_phrases_and_keeps_casing(sample_notes):
    terms = extract_key_terms(sample_notes, limit=10)
    assert "congestion control" in terms
    assert "port number" in terms
    assert "TCP" in terms  # original casing preserved
    assert "provides" not in terms  # generic verb filtered out


def test_key_terms_limit():
    assert extract_key_terms("alpha beta gamma alpha beta alpha", limit=2) == ["alpha", "beta"]
    assert extract_key_terms("anything", limit=0) == []
