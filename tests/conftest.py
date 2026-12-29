"""A fake model: it returns prepared answers in order and remembers the requests."""

import json
from types import SimpleNamespace

import pytest

DRAFT = json.dumps([{"question": "Q1", "answer": "A1"}])
REWRITTEN = json.dumps(
    [{"question": "Q1", "answer": "better"}, {"question": "Q2", "answer": "A2"}]
)
FEEDBACK = json.dumps(
    {
        "strengths": ["Clear questions", "Concise answers"],
        "weaknesses": ["Missing key concept"],
        "recommendations": ["Add question about X"],
        "overall_quality": "good",
    }
)
NOTHING_TO_CHANGE = json.dumps(
    {
        "strengths": ["Clear"],
        "weaknesses": [],
        "recommendations": [],
        "overall_quality": "very good",
    }
)


class FakeModel:
    def __init__(self):
        self.answers: list[str | Exception] = []
        self.requests: list[dict] = []
        self.chat = SimpleNamespace(completions=self)

    def create(self, **request):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        message = SimpleNamespace(content=answer)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.fixture
def model(monkeypatch):
    fake = FakeModel()
    monkeypatch.setattr("anything2anki.workflow.aisuite.Client", lambda: fake)
    return fake


@pytest.fixture
def notes(tmp_path):
    path = tmp_path / "lora.txt"
    path.write_text("LoRA trains two small matrices.", encoding="utf-8")
    return path
