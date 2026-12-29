"""Read the written deck the way Anki does: a zip file with an SQLite database."""

import json
import sqlite3
from zipfile import ZipFile

from anything2anki.anki import NOTE_TYPE, deck_id, write_deck
from anything2anki.schemas import Flashcard


def read_deck(path, folder):
    ZipFile(path).extract("collection.anki2", folder)
    with sqlite3.connect(folder / "collection.anki2") as database:
        notes = [
            row[0].split("\x1f") for row in database.execute("SELECT flds FROM notes")
        ]
        decks = json.loads(database.execute("SELECT decks FROM col").fetchone()[0])
    database.close()
    return notes, decks


def test_the_deck_has_the_cards_and_the_name_of_the_file(tmp_path):
    path = tmp_path / "chapter 3.apkg"
    write_deck([Flashcard(question=" Q ", answer="A")], path)
    notes, decks = read_deck(path, tmp_path)
    assert notes == [["Q", "A"]]
    assert decks[str(deck_id("chapter 3"))]["name"] == "chapter 3"


def test_code_and_line_breaks_survive_in_anki(tmp_path):
    path = tmp_path / "cpp.apkg"
    write_deck([Flashcard(question="vector<int> & size?", answer="1. a\n2. b")], path)
    notes, _ = read_deck(path, tmp_path)
    assert notes == [["vector&lt;int&gt; &amp; size?", "1. a<br>2. b"]]


def test_two_files_become_two_decks():
    assert deck_id("chapter 1") != deck_id("chapter 2")
    # Anki and genanki need ids between 2^30 and 2^31.
    assert all(1 << 30 <= id < 1 << 31 for id in (deck_id("a"), NOTE_TYPE.model_id))
