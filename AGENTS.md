# Notes for coding agents

- `src/anything2anki/workflow.py` has the loop and the three model calls, `prompts.py` the presets and prompts, `schemas.py` what a
  call must return, `anki.py` the deck and the preview, `cli.py` the options.
- Run `make check` before a commit. `make format` applies the safe fixes.
- Tests never call a model: use the fixture `model` in `tests/conftest.py`, which returns prepared answers.
- Do not change `model_id` in `anki.py`: Anki joins the cards of all decks by this number.
- Do not commit `.env`, `.apkg` files or generated previews.
- When a command or an option changes, change `README.md` and `CHANGELOG.md` too.
