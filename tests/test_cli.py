import sys

import pytest

from anything2anki.cli import main
from tests.conftest import DRAFT, FEEDBACK, REWRITTEN


def test_the_deck_is_written_next_to_the_file(notes, model, monkeypatch, capsys):
    model.answers = [DRAFT, FEEDBACK, REWRITTEN]
    monkeypatch.setattr(sys, "argv", ["anything2anki", str(notes), "goal"])
    main()
    assert notes.with_suffix(".apkg").exists()
    assert "Review 1: good. Rewritten: 2 cards" in capsys.readouterr().out


def test_an_error_is_one_line_and_exit_code_1(tmp_path, model, monkeypatch, capsys):
    missing = tmp_path / "missing.txt"
    monkeypatch.setattr(sys, "argv", ["anything2anki", str(missing), "goal"])
    with pytest.raises(SystemExit) as stop:
        main()
    assert stop.value.code == 1
    assert capsys.readouterr().err.startswith("Error: ")
