"""Write flashcards as an Anki deck and as a Markdown preview."""

import hashlib
import html
from collections.abc import Sequence
from pathlib import Path

import genanki

from .schemas import Flashcard

# Anki joins note types with the same id, so this one must stay the same in every
# deck and must not be the id of another tool.
NOTE_TYPE = genanki.Model(
    model_id=1_693_027_451,
    name="anything2anki question and answer",
    fields=[{"name": "Question"}, {"name": "Answer"}],
    templates=[
        {
            "name": "Card 1",
            "qfmt": "{{Question}}",
            "afmt": '{{FrontSide}}<hr id="answer">{{Answer}}',
        }
    ],
)


def write_deck(cards: Sequence[Flashcard], path: Path) -> None:
    """Write an .apkg file. The deck has the name of the file."""
    deck = genanki.Deck(deck_id(path.stem), path.stem)
    for card in cards:
        fields = [as_html(card.question), as_html(card.answer)]
        deck.add_note(genanki.Note(model=NOTE_TYPE, fields=fields))
    genanki.Package(deck).write_to_file(path)


def deck_id(name: str) -> int:
    """The same id for the same name, so that two files become two decks in Anki."""
    digest = hashlib.sha256(name.encode()).digest()
    return (1 << 30) + int.from_bytes(digest[:4]) % (1 << 30)


def as_html(text: str) -> str:
    """Anki fields are HTML. Without this, `vector<int>` loses its last part."""
    return html.escape(text, quote=False).replace("\n", "<br>")


def write_preview(cards: Sequence[Flashcard], path: Path) -> None:
    parts = [f"# Anki cards\n\nTotal cards: {len(cards)}\n"]
    for number, card in enumerate(cards, start=1):
        parts.append(
            f"## Card {number}\n\n**Q:** {card.question}\n\n**A:** {card.answer}\n"
        )
    path.write_text("\n".join(parts), encoding="utf-8")
