import pytest

from anything2anki import ModelError, generate_anki_cards
from anything2anki.prompts import PRESETS
from anything2anki.workflow import parse_cards, parse_feedback
from tests.conftest import DRAFT, FEEDBACK, NOTHING_TO_CHANGE, REWRITTEN


def run(notes, **options):
    return generate_anki_cards(
        notes, "what LoRA trains", notes.with_suffix(".apkg"), **options
    )


def test_a_draft_is_reviewed_and_rewritten(notes, model):
    model.answers = [DRAFT, FEEDBACK, REWRITTEN]
    cards = run(notes)
    assert [card.answer for card in cards] == ["better", "A2"]
    assert notes.with_suffix(".apkg").exists()
    assert "**A:** better" in notes.with_suffix(".md").read_text()
    # Each call gets the goal and the complete text; the last one also the review.
    for request in model.requests:
        text = request["messages"][1]["content"]
        assert "what LoRA trains" in text
        assert "LoRA trains two small matrices." in text
    assert "Add question about X" in model.requests[2]["messages"][1]["content"]


@pytest.mark.parametrize(
    ("options", "calls"),
    [
        ({"preview_only": True}, 1),
        ({"max_reflections": 0}, 1),
        ({}, 3),
        ({"max_reflections": 3}, 7),
    ],
)
def test_number_of_calls(notes, model, options, calls):
    model.answers = [DRAFT, *[FEEDBACK, REWRITTEN] * 3]
    run(notes, **options)
    assert len(model.requests) == calls


def test_a_preview_writes_no_deck(notes, model):
    model.answers = [DRAFT]
    run(notes, preview_only=True)
    assert notes.with_suffix(".md").exists()
    assert not notes.with_suffix(".apkg").exists()


def test_a_review_without_findings_ends_the_loop(notes, model):
    model.answers = [DRAFT, NOTHING_TO_CHANGE]
    cards = run(notes, max_reflections=3)
    assert [card.answer for card in cards] == ["A1"]
    assert notes.with_suffix(".apkg").exists()


@pytest.mark.parametrize("failure", [RuntimeError("rate limit"), "no JSON here"])
def test_a_failed_review_keeps_the_cards_from_before_it(notes, model, capsys, failure):
    model.answers = [DRAFT, FEEDBACK, failure]
    cards = run(notes)
    assert [card.answer for card in cards] == ["A1"]
    assert notes.with_suffix(".apkg").exists()
    assert "Review 1 failed" in capsys.readouterr().err


def test_a_failed_draft_writes_no_file(notes, model):
    model.answers = [RuntimeError("wrong key")]
    with pytest.raises(ModelError, match="wrong key"):
        run(notes)
    assert [path.name for path in notes.parent.iterdir()] == ["lora.txt"]


@pytest.mark.parametrize("preset", PRESETS)
def test_the_preset_reaches_all_three_calls(notes, model, preset):
    model.answers = [DRAFT, FEEDBACK, REWRITTEN]
    run(notes, prompt_preset=preset)
    systems = [request["messages"][0]["content"] for request in model.requests]
    chosen = PRESETS[preset]
    for system, steps in zip(
        systems, (chosen.draft, chosen.judge, chosen.rewrite), strict=True
    ):
        assert all(step in system for step in steps)


def test_an_unknown_preset_is_an_error(notes, model):
    with pytest.raises(ValueError, match="Choose one of: general"):
        run(notes, prompt_preset="typo")


@pytest.mark.parametrize("preview_only", [True, False])
def test_a_markdown_source_is_never_replaced(tmp_path, model, preview_only):
    source = tmp_path / "input.md"
    source.write_text("source")
    model.answers = [DRAFT]
    run(source, preview_only=preview_only, max_reflections=0)
    assert source.read_text() == "source"
    assert (tmp_path / "input.preview.md").is_file()


def test_the_deck_may_not_replace_the_source(notes, model):
    with pytest.raises(ValueError, match="replace the input"):
        generate_anki_cards(notes, "goal", notes)
    assert model.requests == []


def test_an_empty_source_is_an_error(notes, model):
    notes.write_text("  \n")
    with pytest.raises(ValueError, match="empty"):
        run(notes)


def test_a_missing_output_folder_is_created(notes, model):
    model.answers = [DRAFT]
    deck = notes.parent / "new" / "deck.apkg"
    generate_anki_cards(notes, "goal", deck, max_reflections=0)
    assert deck.exists()


def test_text_around_the_json_is_ignored():
    assert parse_cards(f"Here it is:\n```json\n{DRAFT}\n```")[0].question == "Q1"
    assert parse_feedback(f"```json\n{FEEDBACK}\n```").overall_quality == "good"


@pytest.mark.parametrize(
    "answer", ["no JSON", "[broken", "[]", '[{"question": "", "answer": "A"}]']
)
def test_a_wrong_answer_is_an_error(answer):
    with pytest.raises(ModelError):
        parse_cards(answer)


def test_a_review_with_missing_fields_is_an_error():
    with pytest.raises(ModelError, match="overall_quality"):
        parse_feedback(
            '{"strengths": ["Good"], "weaknesses": [], "recommendations": []}'
        )
