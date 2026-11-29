from study_assistant.models import Flashcard, QuizQuestion, StudySet
from study_assistant.storage import StudySetRepository


def sample_set(title="Set"):
    return StudySet(
        title=title,
        summary="Summary.",
        key_terms=["a", "b"],
        flashcards=[Flashcard("Q", "A")],
        quiz=[QuizQuestion("Q?", ["1", "2", "3", "4"], 2, "because")],
        engine="local",
    )


def test_save_and_get_round_trip(tmp_path):
    repo = StudySetRepository(str(tmp_path / "db.sqlite"))
    new_id = repo.save(sample_set(), "source text")
    stored = repo.get(new_id)
    assert stored.title == "Set"
    assert stored.source_text == "source text"
    assert stored.study_set.quiz[0].correct_option == "3"
    assert stored.study_set.flashcards[0].back == "A"


def test_list_recent_newest_first(tmp_path):
    repo = StudySetRepository(str(tmp_path / "db.sqlite"))
    for name in ("one", "two", "three"):
        repo.save(sample_set(name), "src")
    assert [s.title for s in repo.list_recent()] == ["three", "two", "one"]
    assert len(repo.list_recent(limit=2)) == 2


def test_delete(tmp_path):
    repo = StudySetRepository(str(tmp_path / "db.sqlite"))
    new_id = repo.save(sample_set(), "src")
    assert repo.delete(new_id) is True
    assert repo.get(new_id) is None
    assert repo.delete(new_id) is False


def test_in_memory_database():
    repo = StudySetRepository(":memory:")
    new_id = repo.save(sample_set(), "src")
    assert repo.get(new_id) is not None


def test_creates_missing_directory(tmp_path):
    path = tmp_path / "nested" / "dir" / "db.sqlite"
    StudySetRepository(str(path))
    assert path.exists()


def test_connections_are_closed(tmp_path, recwarn):
    import gc
    import warnings

    gc.collect()  # Clear objects left over from earlier tests first.
    recwarn.clear()
    warnings.simplefilter("always", ResourceWarning)
    repo = StudySetRepository(str(tmp_path / "db.sqlite"))
    repo.save(sample_set(), "src")
    repo.list_recent()
    gc.collect()
    assert not [w for w in recwarn if issubclass(w.category, ResourceWarning)]
