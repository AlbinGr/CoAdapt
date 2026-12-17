"""Recorded grading stages, intentionally separate from the exam inputs.

Record validation checks structure and dataset links, not authority to
authorize a final decision or resolve private run references.
"""

from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator

from .models import DatasetContent, DatasetRef, Identifier, PromptRef, Record, Score, Text, require_unique

GradeStage = Literal["assistant_opening", "teacher_opening", "teacher_final"]


class CriterionScore(Record):
    """Points for one criterion; its upper bound depends on the question."""

    criterion_id: Identifier
    points: Score


class Grade(Record):
    """One stage of a case, with the total and references to the materials used."""

    grade_id: Identifier
    case_id: Identifier
    question_id: Identifier
    answer_id: Identifier
    stage: GradeStage
    total: Score
    rationale: Text | None = None
    criterion_scores: tuple[CriterionScore, ...] = ()
    rule_ids: tuple[Identifier, ...] = ()
    rubric_version: Identifier
    rule_set_version: Identifier | None = None
    prompt_ref: PromptRef | None = None
    decision_ref: Identifier | None = None

    @model_validator(mode="after")
    def check_stage(self) -> Self:
        """Require a decision reference only for the final stage."""

        if (self.stage == "teacher_final") != (self.decision_ref is not None):
            raise ValueError("a decision_ref is required for teacher_final and only allowed for that stage")
        require_unique((score.criterion_id for score in self.criterion_scores), "scored criterion_id")
        require_unique(self.rule_ids, "cited rule_id")
        return self


class GradeBook(Record):
    """The recorded grades for one teacher and dataset version in one run."""

    schema_version: Literal[1] = 1
    dataset: DatasetRef
    run_id: Identifier
    teacher_id: Identifier
    grades: tuple[Grade, ...] = ()

    @model_validator(mode="after")
    def check_cases(self) -> Self:
        """Enforce one case per answer and at most one record for each stage."""

        require_unique((grade.grade_id for grade in self.grades), "grade_id")
        # Check both directions so a case cannot switch answers or be split across IDs.
        cases: dict[str, str] = {}
        answers: dict[str, str] = {}
        stages: set[tuple[str, GradeStage]] = set()
        for grade in self.grades:
            if cases.setdefault(grade.case_id, grade.answer_id) != grade.answer_id:
                raise ValueError(f"case {grade.case_id} refers to multiple answers")
            if answers.setdefault(grade.answer_id, grade.case_id) != grade.case_id:
                raise ValueError(f"answer {grade.answer_id} appears in multiple cases for this teacher and run")
            key = grade.case_id, grade.stage
            if key in stages:
                raise ValueError(f"duplicate {grade.stage} for case {grade.case_id}")
            stages.add(key)
        return self

    def validate_for(self, content: DatasetContent) -> None:
        """Check links and point caps against the exact dataset ID and version."""

        if self.dataset != content.dataset:
            raise ValueError("grade book and exam data must refer to the same dataset ID and version")
        answers = {answer.answer_id: answer for answer in content.answers}
        questions = {question.question_id: question for question in content.exam.questions}
        criteria = {
            question_id: {item.criterion_id: item for item in content.exam.criteria_for(question)}
            for question_id, question in questions.items()
        }
        for grade in self.grades:
            answer = answers.get(grade.answer_id)
            if answer is None:
                raise ValueError(f"grade {grade.grade_id}: unknown answer_id {grade.answer_id}")
            if grade.question_id != answer.question_id:
                raise ValueError(f"grade {grade.grade_id}: question_id does not match answer {grade.answer_id}")
            question = questions[grade.question_id]
            if grade.total > question.max_score:
                raise ValueError(f"grade {grade.grade_id}: total exceeds max_score ({question.max_score})")
            # Criterion points are checked independently; they never recompute the total.
            for score in grade.criterion_scores:
                criterion = criteria[question.question_id].get(score.criterion_id)
                if criterion is None:
                    raise ValueError(f"grade {grade.grade_id}: unknown criterion_id {score.criterion_id}")
                if score.points > criterion.max_score:
                    raise ValueError(
                        f"grade {grade.grade_id}: {score.criterion_id} exceeds max_score ({criterion.max_score})"
                    )

    def grades_for_question(self, question_id: str) -> tuple[Grade, ...]:
        """Filter in archive order; no matching records yields an empty tuple."""

        return tuple(grade for grade in self.grades if grade.question_id == question_id)


def read_grades(path: Path, content: DatasetContent) -> GradeBook:
    """Read an explicitly supplied local archive and validate all its dataset links."""
    try:
        book = GradeBook.model_validate_json(path.read_bytes())
        book.validate_for(content)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    return book
