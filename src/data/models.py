"""Versioned exam inputs and the official context for grading one answer.

Recorded grades, evaluation labels, and private teacher rules are not inputs
to these models.
"""

from collections.abc import Iterable
from typing import Annotated, Literal, Self

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
    model_validator,
)

Identifier = Annotated[str, StringConstraints(pattern=r"^\S+$")]
Text = Annotated[str, StringConstraints(pattern=r"\S")]
# Reject numeric strings and non-finite values before checking score bounds.
FiniteNumber = Annotated[float, Field(strict=True, allow_inf_nan=False)]
Score = Annotated[FiniteNumber, Field(ge=0)]
PositiveNumber = Annotated[FiniteNumber, Field(gt=0)]
RuleParameter = StrictBool | StrictInt | FiniteNumber | str


class Record(BaseModel):
    """Reject unexpected fields and prevent reassignment of validated fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def require_unique(values: Iterable[str], field: str) -> None:
    """Report the first duplicate ID with its field and value."""

    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {field}: {value}")
        seen.add(value)


class DatasetRef(Record):
    """Identify the dataset revision against which external records are checked."""

    dataset_id: Identifier
    version: Identifier


class PromptRef(Record):
    """Identify a versioned template without storing or resolving its body."""

    prompt_id: Identifier
    version: Identifier


class Rule(Record):
    """Rubric text with a stable ID and a key for the behavior it targets."""

    rule_id: Identifier
    target_key: Identifier
    text: Text
    parameters: dict[Identifier, RuleParameter] = Field(
        default_factory=dict, json_schema_extra={"additionalProperties": False},
    )


class Criterion(Record):
    """A scoring dimension with a point cap and an optional relative weight."""

    criterion_id: Identifier
    text: Text
    max_score: PositiveNumber
    weight: PositiveNumber | None = None


class RubricScope(Record):
    """Optional official materials shared by an exam or local to one question."""

    instructions: Text | None = None
    official_rules: tuple[Rule, ...] = ()
    criteria: tuple[Criterion, ...] = ()

    @model_validator(mode="after")
    def check_criteria(self) -> Self:
        """Allow a shared criterion to be overridden, but reject ties within one scope."""

        require_unique((criterion.criterion_id for criterion in self.criteria), "criterion_id within scope")
        return self


class Question(RubricScope):
    """One prompt, its score scale, and an optional example solution."""

    question_id: Identifier
    prompt: Text
    max_score: PositiveNumber
    reference_answer: Text | None = None


class Exam(RubricScope):
    """An ordered set of questions with shared official grading materials."""

    # Read the bundled fixture's legacy keys but write the canonical field names.
    exam_id: Identifier = Field(validation_alias=AliasChoices("exam_id", "task_id"))
    name: Text = Field(validation_alias=AliasChoices("name", "title"))
    questions: Annotated[tuple[Question, ...], Field(min_length=1)]
    prompt_refs: tuple[PromptRef, ...] = ()

    @model_validator(mode="after")
    def check_ids(self) -> Self:
        """Keep question lookup and citations to official rules unambiguous."""

        require_unique((question.question_id for question in self.questions), "question_id")
        scopes = (self, *self.questions)
        require_unique((rule.rule_id for scope in scopes for rule in scope.official_rules), "rule_id")
        return self

    def criteria_for(self, question: Question) -> tuple[Criterion, ...]:
        """Resolve criteria for a question in this exam; local IDs override shared ones."""
        return tuple({
            criterion.criterion_id: criterion for criterion in (*self.criteria, *question.criteria)
        }.values())


class Answer(Record):
    """An answer linked to one question, optionally derived from another answer."""

    answer_id: Identifier
    question_id: Identifier
    text: Text
    split: Literal["development", "held_out"]
    source_ref: Identifier | None = None
    parent_answer_id: Identifier | None = None


class DatasetContent(Record):
    """One dataset version's exam and submissions, without recorded grades."""

    schema_version: Literal[1] = 1
    dataset: DatasetRef
    exam: Exam
    answers: tuple[Answer, ...] = ()

    @model_validator(mode="after")
    def check_answers(self) -> Self:
        """Validate answer links and keep variants with their parents to prevent split leakage."""

        require_unique((answer.answer_id for answer in self.answers), "answer_id")
        by_id = {answer.answer_id: answer for answer in self.answers}
        question_ids = {question.question_id for question in self.exam.questions}
        links: dict[str, str] = {}
        for answer in self.answers:
            if answer.question_id not in question_ids:
                raise ValueError(f"answer {answer.answer_id}: unknown question_id {answer.question_id}")
            if answer.parent_answer_id is not None:
                parent = by_id.get(answer.parent_answer_id)
                if parent is None:
                    raise ValueError(f"answer {answer.answer_id}: unknown parent_answer_id {answer.parent_answer_id}")
                if (parent.question_id, parent.split) != (answer.question_id, answer.split):
                    raise ValueError(f"answer {answer.answer_id}: parent must have the same question and split")
                links[answer.answer_id] = parent.answer_id

        # Reuse verified chains; only IDs revisited in the current walk form a cycle.
        checked: set[str] = set()
        for child in links:
            chain: set[str] = set()
            while child in links and child not in checked:
                if child in chain:
                    raise ValueError(f"cycle in parent_answer_id lineage at {child}")
                chain.add(child)
                child = links[child]
            checked.update(chain)
        return self


class LearnerInput(Record):
    """One selected answer and official context, with no grades or source metadata."""

    exam_id: Identifier
    instructions: Text | None = None
    official_rules: tuple[Rule, ...]
    effective_criteria: tuple[Criterion, ...]
    question: Question
    answer_id: Identifier
    answer_text: Text
