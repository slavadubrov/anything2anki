"""The command anything2anki."""

import argparse
import sys
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

from .prompts import PRESETS
from .workflow import DEFAULT_MODEL, ModelError, generate_anki_cards


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="anything2anki",
        description="Turn a text or Markdown file into an Anki deck.",
    )
    parser.add_argument("file", type=Path, help="text or Markdown file in UTF-8")
    parser.add_argument("goal", help='what you want to learn, e.g. "what LoRA trains"')
    parser.add_argument(
        "-o", "--output", type=Path, help="deck to write (default: FILE.apkg)"
    )
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        help="provider:model for all calls (default: %(default)s)",
    )
    parser.add_argument(
        "--preset",
        default="general",
        choices=list(PRESETS),
        help="kind of question to ask (default: %(default)s)",
    )
    parser.add_argument(
        "--max-reflections",
        type=int,
        default=1,
        metavar="N",
        help="highest number of reviews, two calls each (default: %(default)s)",
    )
    parser.add_argument(
        "--preview-only",
        action="store_true",
        help="write only the Markdown preview, with the first draft and no review",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    load_dotenv(find_dotenv(usecwd=True))
    try:
        generate_anki_cards(
            file_path=args.file,
            learning_description=args.goal,
            output_path=args.output or args.file.with_suffix(".apkg"),
            model=args.model,
            preview_only=args.preview_only,
            max_reflections=args.max_reflections,
            prompt_preset=args.preset,
        )
    except (OSError, ValueError, ModelError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
