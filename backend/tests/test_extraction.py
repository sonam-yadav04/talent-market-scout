
from types import SimpleNamespace

from app.extraction import extract_skills
from app.schemas import BatchSkills, PostingSkills


class FakeExtractor:
    """A fake LLM extractor that returns predefined responses."""

    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        return next(self.responses)


class FakeLLM:
    def __init__(self, extractor):
        self.extractor = extractor

    def with_structured_output(self, schema):
        return self.extractor


def test_extract_skills_single_batch(monkeypatch):
    postings = [
        {"title": "Python Developer", "description": "Python and Django"},
        {"title": "React Developer", "description": "React and JavaScript"},
    ]

    fake_response = BatchSkills(
        postings=[
            PostingSkills(index=0, skills=["Python", "Django"]),
            PostingSkills(index=1, skills=["React", "JavaScript"]),
        ]
    )

    fake_extractor = FakeExtractor([fake_response])

    monkeypatch.setattr(
        "app.extraction.get_llm",
        lambda: FakeLLM(fake_extractor)
    )

    skills, errors = extract_skills(postings, batch_size=25)

    assert skills == [
        ["Python", "Django"],
        ["React", "JavaScript"],
    ]
    assert errors == []
    assert fake_extractor.calls == 1


def test_extract_skills_multiple_batches(monkeypatch):
    postings = [
        {"title": "Job 1", "description": "Python"},
        {"title": "Job 2", "description": "React"},
        {"title": "Job 3", "description": "Java"},
    ]

    responses = [
        BatchSkills(
            postings=[
                PostingSkills(index=0, skills=["Python"]),
                PostingSkills(index=1, skills=["React"]),
            ]
        ),
        BatchSkills(
            postings=[
                PostingSkills(index=0, skills=["Java"]),
            ]
        ),
    ]

    fake_extractor = FakeExtractor(responses)

    monkeypatch.setattr(
        "app.extraction.get_llm",
        lambda: FakeLLM(fake_extractor)
    )

    skills, errors = extract_skills(postings, batch_size=2)

    assert skills == [
        ["Python"],
        ["React"],
        ["Java"],
    ]
    assert errors == []
    assert fake_extractor.calls == 2


def test_extract_skills_handles_batch_failure(monkeypatch):
    postings = [
        {"title": "Job 1", "description": "Python"},
        {"title": "Job 2", "description": "React"},
        {"title": "Job 3", "description": "Java"},
    ]

    responses = [
        RuntimeError("LLM service unavailable"),
        BatchSkills(
            postings=[
                PostingSkills(index=0, skills=["Java"]),
            ]
        ),
    ]

    fake_extractor = FakeExtractor(responses)

    def fake_invoke(messages):
        response = next(fake_extractor.responses)
        fake_extractor.calls += 1

        if isinstance(response, Exception):
            raise response

        return response

    fake_extractor.invoke = fake_invoke

    monkeypatch.setattr(
        "app.extraction.get_llm",
        lambda: FakeLLM(fake_extractor)
    )

    skills, errors = extract_skills(postings, batch_size=2)

    assert skills == [
        [],
        [],
        ["Java"],
    ]
    assert len(errors) == 1
    assert "LLM service unavailable" in errors[0]
    assert fake_extractor.calls == 2
