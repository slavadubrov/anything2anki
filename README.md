# anything2anki

Turn a text or Markdown file into an [Anki](https://apps.ankiweb.net/) deck. You say what you want to learn, a language model
writes question and answer cards, reviews them and rewrites them.

Use it for lecture notes, a book chapter or documentation. You can read the cards as Markdown before you import them.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/review-loop.dark.svg">
  <img alt="The first call writes cards, the judge returns weaknesses and recommendations, and the third call writes all cards again; then the deck and a preview are written" src="docs/diagrams/review-loop.svg" width="840">
</picture>

## Make a deck

You need [uv](https://docs.astral.sh/uv/), Make and an OpenAI API key. A run costs money: three calls, each with the complete
text of your file.

```bash
git clone https://github.com/slavadubrov/anything2anki
cd anything2anki
make setup
cp .env.example .env        # then put your key into .env
uv run anything2anki notes.txt "what LoRA trains"
```

The command writes two files next to `notes.txt`:

- `notes.apkg`: open it in Anki with *File, Import*. The deck has the name of the file.
- `notes.md`: the same cards as text. If your source is `notes.md`, this file is `notes.preview.md`.

## Options

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/calls-per-option.dark.svg">
  <img alt="--preview-only and --max-reflections 0 make one call, the default makes three, --max-reflections 3 makes up to seven" src="docs/diagrams/calls-per-option.svg" width="840">
</picture>

| Option | Default | Meaning |
| --- | --- | --- |
| `--preset` | `general` | the kind of question, see below |
| `--max-reflections N` | `1` | the highest number of reviews |
| `--preview-only` | off | only the Markdown file, with the first draft |
| `--output`, `-o` | `FILE.apkg` | the deck to write; the preview goes next to it |
| `--model`, `-m` | `openai:gpt-6-luna` | `provider:model`, with a provider that [aisuite](https://github.com/andrewyng/aisuite) knows |

A preset changes what all three calls look for:

| Preset | The cards ask for |
| --- | --- |
| `general` | the main facts, clear and complete |
| `cloze` | one missing fact, with a short noun phrase as the answer |
| `concepts` | why and how something works |
| `procedures` | steps in the right order, with their conditions |
| `programming` | exact names, guarantees and edge cases |

For another provider, install its package too, for example with `uv add "aisuite[anthropic]"`, and put its key into `.env`.

## What can go wrong

- **An answer without valid JSON.** The prompt contains the schema, and the code checks every answer against it. There is no
  second try. If the first draft fails, the command ends with exit code 1 and writes no file. If a review fails, the deck gets
  the cards from before that review.
- **A long file.** The text is not split, so it must fit into the context of the model. Long texts also give weaker cards: use
  one chapter for each run.
- **A second run.** The model writes other cards each time. If you import both decks, Anki keeps both sets.
- **Wrong cards.** The judge is the same model that wrote them. Read the preview before you learn from it.

## Use it from Python

```python
from anything2anki import generate_anki_cards

cards = generate_anki_cards(
    file_path="notes.txt",
    learning_description="what LoRA trains",
    output_path="notes.apkg",
    max_reflections=2,
    prompt_preset="concepts",
)
print(cards[0].question, cards[0].answer)
```

Set `OPENAI_API_KEY` in the environment: only the command reads `.env`. The prompts are in
[`prompts.py`](src/anything2anki/prompts.py): add an entry to `PRESETS` for your own kind of question. The
loop is in [`workflow.py`](src/anything2anki/workflow.py).

## Development

`make check` runs Ruff, Pyrefly, Skylos and the tests, which use a fake model. `make help` lists all targets. The project
supports Python 3.12 and later; 3.14 is the default.

License: [MIT](LICENSE).
