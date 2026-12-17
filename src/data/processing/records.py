"""Draft exam and separately loaded reference records for external sources."""

from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from ..models import (
    DatasetRef,
    FiniteNumber,
    Identifier,
    PositiveNumber,
    PromptRef,
    Record,
    RubricScope,
    RuleParameter,
    Text,
    require_unique,
)

Split = Literal["development", "held_out"]


class DraftQuestion(RubricScope):
    """Keep unknown grading inputs null rather than guessing values."""

    question_id: Identifier
    prompt: Text | None = None
    max_score: PositiveNumber | None = None
    reference_answer: Text | None = None
    image_file: Identifier | None = Field(default=None, exclude_if=lambda value: value is None)
    source_material: Text | None = Field(default=None, exclude_if=lambda value: value is None)


class DraftExam(RubricScope):
    exam_id: Identifier
    name: Text
    questions: Annotated[tuple[DraftQuestion, ...], Field(min_length=1)]
    prompt_refs: tuple[PromptRef, ...] = ()


class DraftAnswer(Record):
    answer_id: Identifier
    question_id: Identifier
    text: Text | None = None
    split: Split | None = None


class DatasetDraft(Record):
    """An unapproved dataset with the same question/answer links as DatasetContent."""

    schema_version: Literal[1] = 1
    status: Literal["draft"]
    dataset: DatasetRef
    exam: DraftExam
    answers: tuple[DraftAnswer, ...]

    @model_validator(mode="after")
    def check_links(self) -> Self:
        if self.exam.exam_id != self.dataset.dataset_id:
            raise ValueError("a processed exam_id must match its dataset_id")
        require_unique((question.question_id for question in self.exam.questions), "question_id")
        require_unique((answer.answer_id for answer in self.answers), "answer_id")
        scopes = (self.exam, *self.exam.questions)
        require_unique((rule.rule_id for scope in scopes for rule in scope.official_rules), "rule_id")
        question_ids = {question.question_id for question in self.exam.questions}
        for answer in self.answers:
            if answer.question_id not in question_ids:
                raise ValueError(f"answer {answer.answer_id}: unknown question_id {answer.question_id}")
        return self


class ReferenceRecord(Record):
    """One source row's grading labels and provenance; not a live Grade record."""

    question_id: Identifier
    source_file: Identifier
    source_row: Annotated[int, Field(gt=0)]
    source_question_key: str | None = None
    source_answer_key: str | None = None
    corpus: str | None = None
    upstream_split: Identifier | None = None
    scores: dict[Identifier, FiniteNumber | None]
    score_maxima: dict[Identifier, PositiveNumber] = Field(default_factory=dict)
    metadata: dict[Identifier, RuleParameter | None] = Field(default_factory=dict)
    source_member: Text | None = Field(default=None, exclude_if=lambda value: value is None)


class ReferenceSet(Record):
    schema_version: Literal[1] = 1
    dataset: DatasetRef
    by_answer_id: dict[Identifier, ReferenceRecord]

    def validate_for(self, draft: DatasetDraft) -> None:
        answers = {answer.answer_id: answer.question_id for answer in draft.answers}
        if self.dataset != draft.dataset or self.by_answer_id.keys() != answers.keys():
            raise ValueError("reference set must match the draft's dataset version and answer IDs")
        for answer_id, record in self.by_answer_id.items():
            if record.question_id != answers[answer_id]:
                raise ValueError(f"reference for {answer_id}: question_id does not match draft")


def read_draft(directory: Path) -> DatasetDraft:
    """Read only the exam and answers, never restricted labels."""
    return DatasetDraft.model_validate_json((directory / "dataset.json").read_bytes())


def read_references(directory: Path, draft: DatasetDraft) -> ReferenceSet:
    """Explicitly load restricted labels and verify their links to the draft."""
    path = directory / "restricted" / "references.json"
    references = ReferenceSet.model_validate_json(path.read_bytes())
    references.validate_for(draft)
    return references
