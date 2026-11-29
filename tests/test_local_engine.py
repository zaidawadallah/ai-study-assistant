from study_assistant.local_engine import LocalEngine


def make_set(notes, cards=8, questions=5):
    return LocalEngine(seed=7).generate(notes, "Test", cards, questions)


def test_generates_all_sections(sample_notes):
    study_set = make_set(sample_notes)
    assert study_set.engine == "local"
    assert study_set.summary
    assert study_set.key_terms
    assert study_set.flashcards
    assert study_set.quiz


def test_respects_requested_counts(sample_notes):
    study_set = make_set(sample_notes, cards=3, questions=3)
    assert len(study_set.flashcards) <= 3
    assert len(study_set.quiz) <= 3


def test_definition_flashcards(sample_notes):
    fronts = {card.front: card.back for card in make_set(sample_notes).flashcards}
    assert "What is TCP?" in fronts
    assert fronts["What is TCP?"].startswith("A connection-oriented protocol")
    assert "What is a port number?" in fronts  # leading article lowercased


def test_heading_is_not_a_definition(sample_notes):
    fronts = [card.front for card in make_set(sample_notes).flashcards]
    assert not any("Computer Networks" in front for front in fronts)


def test_quiz_questions_are_well_formed(sample_notes):
    for question in make_set(sample_notes).quiz:
        assert len(question.options) == 4
        assert len(set(question.options)) == 4
        assert 0 <= question.answer_index < 4
        assert "_____" in question.question
        # The answer must not appear in the question text.
        assert question.correct_option.lower() not in question.question.lower()


def test_summary_is_shorter_than_source(sample_notes):
    study_set = make_set(sample_notes)
    assert len(study_set.summary) < len(sample_notes) / 2


def test_same_seed_gives_same_output(sample_notes):
    first = LocalEngine(seed=1).generate(sample_notes, "A", 5, 5)
    second = LocalEngine(seed=1).generate(sample_notes, "A", 5, 5)
    assert first.to_dict() == second.to_dict()


def test_handles_text_without_definitions():
    notes = ("Photosynthesis happens in plants and uses sunlight. " * 3) + "Plants store energy as glucose for later use."
    study_set = make_set(notes)
    assert study_set.summary  # never crashes; may produce few cards/questions
