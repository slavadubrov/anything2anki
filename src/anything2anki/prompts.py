"""The prompts of the three model calls: draft, judge and rewrite."""

import json
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel

from .schemas import Feedback, Flashcard, FlashcardList


@dataclass(frozen=True)
class Preset:
    """What each of the three calls pays attention to."""

    draft: tuple[str, ...]
    judge: tuple[str, ...]
    rewrite: tuple[str, ...]


PRESETS = {
    "general": Preset(
        draft=(
            "Plan the content you will produce so it fits the schema.",
            "Cross-check that every field is complete and consistent with the source material.",
        ),
        judge=(
            "Inspect the JSON schema to understand required fields.",
            "Evaluate completeness, clarity, and accuracy against the source.",
            "Identify strengths, weaknesses, and concrete improvements.",
        ),
        rewrite=(
            "Address feedback precisely while preserving faithfulness to the text.",
            "Improve clarity, atomicity, and coverage; remove redundancy.",
            "Ensure every field is complete and consistent.",
        ),
    ),
    "cloze": Preset(
        draft=(
            "Plan atomic cards where each question targets a single missing fact suitable for cloze-style phrasing.",
            "Ensure each answer is a short, specific noun phrase; avoid multi-part or compound answers.",
            "Avoid pronouns or ambiguous references in questions; include minimal context to be self-contained.",
        ),
        judge=(
            "Verify each card is atomic and cloze-suitable (one key deletion).",
            "Check for ambiguity, pronouns without referents, and multi-part answers.",
            "Identify missing high-yield facts and redundancies.",
        ),
        rewrite=(
            "Revise to cloze-ready, single-fact cards; remove ambiguity.",
            "Split compound items; ensure answers are short noun phrases.",
            "Keep one fact per card; ensure it is answerable from the prompt alone.",
        ),
    ),
    "concepts": Preset(
        draft=(
            "Emphasize conceptual understanding: prioritize why/how questions over rote facts.",
            "Each card should test a single mechanism, principle, or causal relation.",
            "Keep answers concise but explanatory; avoid trivia and vague language.",
        ),
        judge=(
            "Assess conceptual depth: do cards test mechanisms and causes, not trivia.",
            "Flag vagueness and suggest sharper prompts/answers.",
            "Identify coverage gaps for core ideas; remove low-yield detail.",
        ),
        rewrite=(
            "Refactor toward mechanism/why/how questions with concise but explanatory answers.",
            "Remove low-yield trivia; add missing core concepts.",
            "Ensure each card tests a single idea.",
        ),
    ),
    "procedures": Preset(
        draft=(
            "Focus on procedures: steps, order, preconditions, and outcomes.",
            "Ensure one procedure or step-sequence per card; test ordering where relevant.",
            "Answers should state steps succinctly in the correct order.",
        ),
        judge=(
            "Verify steps are correct, ordered, and minimal per card.",
            "Note missing preconditions/postconditions and common pitfalls.",
            "Suggest splitting compound procedures into separate cards.",
        ),
        rewrite=(
            "Rework cards to present correct step order and necessary conditions.",
            "Split multi-step compounds; keep each card focused.",
            "Use clear, imperative phrasing where appropriate.",
        ),
    ),
    "programming": Preset(
        draft=(
            "Target APIs, invariants, edge cases, complexity, and exact terminology.",
            "Use precise names/signatures; do not invent functions or behaviors not present in the text.",
            "Keep answers factual and minimal; include tiny code snippets only if necessary (no markdown fences).",
        ),
        judge=(
            "Validate correctness of terminology, API names, and behavior.",
            "Check for invented details or ambiguity; prefer precise phrasing.",
            "Recommend cards about guarantees, complexity, and edge cases.",
        ),
        rewrite=(
            "Correct terminology and ensure API signatures/behaviors reflect the source.",
            "Add high-value cards (guarantees, complexity, pitfalls); remove speculation.",
            "Include minimal code snippets only if essential (no markdown).",
        ),
    ),
}

READ_SCHEMA = "Inspect the JSON schema to understand required fields."
ONLY_JSON = "Output only valid JSON that conforms to the {}—no commentary or markdown."


def draft_system(preset: str) -> str:
    return (
        "You are an expert at creating educational flashcards for spaced repetition.\n"
        f"{_steps(READ_SCHEMA, *PRESETS[preset].draft, ONLY_JSON.format('schema'))}\n\n"
        "You must produce JSON matching this schema:\n"
        f"{_schema(FlashcardList)}\n\n"
        "The flashcards should be clear, test key concepts, and stay faithful to the provided text."
    )


def judge_system(preset: str) -> str:
    return (
        "You are an expert evaluator of educational flashcards.\n"
        f"{_steps(*PRESETS[preset].judge, ONLY_JSON.format('feedback schema'))}\n\n"
        "Provide constructive feedback that follows this schema:\n"
        f"{_schema(Feedback)}\n\n"
        "Focus on completeness, clarity, factual accuracy, educational value, and coverage.\n"
        "If the cards need no change, leave weaknesses and recommendations empty."
    )


def rewrite_system(preset: str) -> str:
    return (
        "You are an expert at improving educational flashcards.\n"
        f"{_steps(*PRESETS[preset].rewrite, ONLY_JSON.format('schema'))}\n\n"
        "Return improved flashcards that fit this schema:\n"
        f"{_schema(FlashcardList)}\n\n"
        "Ensure the revised set addresses the review feedback while staying accurate."
    )


def draft_request(goal: str, text: str) -> str:
    return f"""Learning objective: "{goal}"

Source text:
{text}

Extract essential knowledge and express it as flashcards."""


def judge_request(goal: str, text: str, cards: Sequence[Flashcard]) -> str:
    return f"""Learning objective: "{goal}"

Source text:
{text}

Generated flashcards:
{_as_json(cards)}

Assess the flashcards and describe how to improve them."""


def rewrite_request(
    goal: str, text: str, cards: Sequence[Flashcard], feedback: Feedback
) -> str:
    return f"""Learning objective: "{goal}"

You are improving existing flashcards based on structured feedback.

Original flashcards:
{_as_json(cards)}

Feedback summary:
{json.dumps(feedback.model_dump(), indent=2, ensure_ascii=False)}

Source text:
{text}

Revise the flashcards so they address the feedback while staying accurate to the text."""


def _steps(*steps: str) -> str:
    numbered = [f"{number}. {step}" for number, step in enumerate(steps, start=1)]
    return "\n".join(["Follow Schema-Guided Reasoning (SGR):", *numbered])


def _schema(model: type[BaseModel]) -> str:
    return json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False)


def _as_json(cards: Sequence[Flashcard]) -> str:
    return json.dumps(
        [card.model_dump() for card in cards], indent=2, ensure_ascii=False
    )
