"""What the three model calls must return. The prompts contain these schemas."""

from typing import Annotated

from pydantic import BaseModel, Field, RootModel, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Flashcard(BaseModel):
    """Structured representation of a single flashcard."""

    question: Text = Field(description="The prompt the learner should answer")
    answer: Text = Field(description="The canonical answer for the prompt")


class FlashcardList(RootModel[list[Flashcard]]):
    """A list of flashcards."""

    root: list[Flashcard] = Field(min_length=1)


class Feedback(BaseModel):
    """The review of a set of flashcards. An empty list means: nothing to report."""

    strengths: list[Text] = Field(description="Positive aspects of the flashcards")
    weaknesses: list[Text] = Field(description="Issues that need to be addressed")
    recommendations: list[Text] = Field(description="Actionable suggestions")
    overall_quality: Text = Field(description="Summary judgement of the flashcard set")
