"""From a text file to an Anki deck: a draft, then review and rewrite, then two files."""

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import aisuite
from pydantic import BaseModel, ValidationError

from . import prompts
from .anki import write_deck, write_preview
from .schemas import Feedback, Flashcard, FlashcardList

DEFAULT_MODEL = "openai:gpt-6-luna"


class ModelError(RuntimeError):
    """A model call failed, or its answer does not have the form that the prompt asks for."""


def generate_anki_cards(
    file_path: str | Path,
    learning_description: str,
    output_path: str | Path,
    model: str = DEFAULT_MODEL,
    preview_only: bool = False,
    max_reflections: int = 1,
    prompt_preset: str = "general",
) -> list[Flashcard]:
    """Write a deck and a Markdown preview, and return the cards.

    Args:
        file_path: A text or Markdown file in UTF-8.
        learning_description: What you want to learn from the file.
        output_path: The .apkg file. The preview goes next to it.
        model: The model for all calls, as "provider:name".
        preview_only: Write only the preview, with the first draft.
        max_reflections: The highest number of reviews. A review is two calls. The loop
            ends earlier when a review finds nothing to change.
        prompt_preset: The kind of question to ask, a key of prompts.PRESETS.
    """
    if prompt_preset not in prompts.PRESETS:
        known = ", ".join(prompts.PRESETS)
        raise ValueError(f"Unknown preset {prompt_preset!r}. Choose one of: {known}")
    source, deck = Path(file_path), Path(output_path)
    text = read_source(source)
    preview = preview_path(source, deck)
    deck.parent.mkdir(parents=True, exist_ok=True)  # before the calls that cost money

    calls = ModelCalls(
        aisuite.Client(), model, prompt_preset, learning_description, text
    )
    cards = calls.draft()
    print(f"Draft: {len(cards)} cards")
    if not preview_only:
        cards = review(calls, cards, max_reflections)
        write_deck(cards, deck)
        print(f"Deck: {deck}")
    write_preview(cards, preview)
    print(f"Preview: {preview}")
    return cards


def review(
    calls: "ModelCalls", cards: list[Flashcard], max_reflections: int
) -> list[Flashcard]:
    """Let the model judge and rewrite the cards until nothing is left to change."""
    for number in range(1, max_reflections + 1):
        try:
            feedback = calls.judge(cards)
            if not feedback.weaknesses and not feedback.recommendations:
                print(f"Review {number}: nothing to change")
                break
            cards = calls.rewrite(cards, feedback)
        except ModelError as error:
            # The cards from before this review are complete. Do not lose them.
            print(
                f"Review {number} failed. The deck gets the cards from before it. {error}",
                file=sys.stderr,
            )
            break
        print(
            f"Review {number}: {feedback.overall_quality}. Rewritten: {len(cards)} cards"
        )
    return cards


@dataclass
class ModelCalls:
    """The three calls. Each one sends the goal and the complete source text."""

    client: aisuite.Client
    model: str
    preset: str
    goal: str
    text: str

    def draft(self) -> list[Flashcard]:
        request = prompts.draft_request(self.goal, self.text)
        answer = self._ask(prompts.draft_system(self.preset), request)
        return parse_cards(answer)

    def judge(self, cards: Sequence[Flashcard]) -> Feedback:
        request = prompts.judge_request(self.goal, self.text, cards)
        answer = self._ask(prompts.judge_system(self.preset), request)
        return parse_feedback(answer)

    def rewrite(
        self, cards: Sequence[Flashcard], feedback: Feedback
    ) -> list[Flashcard]:
        request = prompts.rewrite_request(self.goal, self.text, cards, feedback)
        answer = self._ask(prompts.rewrite_system(self.preset), request)
        return parse_cards(answer)

    def _ask(self, system: str, request: str) -> str:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": request},
        ]
        try:
            response = self.client.chat.completions.create(
                model=self.model, messages=messages
            )
        except Exception as error:  # each provider has its own error classes
            raise ModelError(f"The call to {self.model} failed: {error}") from error
        return response.choices[0].message.content or ""


def parse_cards(answer: str) -> list[Flashcard]:
    return _parse(answer, "[", "]", FlashcardList).root


def parse_feedback(answer: str) -> Feedback:
    return _parse(answer, "{", "}", Feedback)


def _parse[T: BaseModel](answer: str, first: str, last: str, schema: type[T]) -> T:
    """Check the JSON in an answer. Models often write text or a code fence around it."""
    start, end = answer.find(first), answer.rfind(last)
    if start == -1 or end < start:
        raise ModelError(f"The answer of the model has no JSON: {answer[:200]!r}")
    try:
        return schema.model_validate_json(answer[start : end + 1])
    except ValidationError as error:
        raise ModelError(
            f"The answer of the model does not fit the schema: {error}"
        ) from error


def read_source(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"The input file is empty: {path}")
    return text


def preview_path(source: Path, deck: Path) -> Path:
    """The Markdown file next to the deck. It never replaces the source, for example notes.md."""
    if same_file(source, deck):
        raise ValueError("The deck would replace the input file")
    for candidate in (deck.with_suffix(".md"), deck.with_suffix(".preview.md")):
        if not same_file(candidate, source) and not same_file(candidate, deck):
            return candidate
    raise ValueError("The preview would replace the input file. Choose another output")


def same_file(a: Path, b: Path) -> bool:
    """True also for links, and for Notes.md and notes.md on a disk that ignores case."""
    return a.resolve() == b.resolve() or (a.exists() and b.exists() and a.samefile(b))
