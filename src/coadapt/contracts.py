"""Validated records for the total-score grading baseline."""

from collections.abc import Collection, Iterable
from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
    model_validator,
)

Identifier = Annotated[str, StringConstraints(pattern=r"^\S+$")]
NonBlankText = Annotated[str, StringConstraints(pattern=r"\S")]
FiniteNumber = Annotated[float, Field(strict=True, allow_inf_nan=False)]
Score = Annotated[FiniteNumber, Field(ge=0)]
RuleParameter = StrictBool | StrictInt | FiniteNumber | str


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _require_unique(ids: Iterable[str], field_name: str) -> None:
    seen: set[str] = set()
    for identifier in ids:
        if identifier in seen:
            raise ValueError(f"duplicate {field_name}: {identifier}")
        seen.add(identifier)


class Rule(Contract):
    rule_id: Identifier
    target_key: Identifier
    text: NonBlankText
    parameters: dict[Identifier, RuleParameter] = Field(default_factory=dict)


class AtomicTask(Contract):
    question_id: Identifier
    prompt: NonBlankText
    max_score: Annotated[Score, Field(gt=0)]
    reference_answer: NonBlankText | None = None
    official_rules: tuple[Rule, ...]


class GlobalTask(Contract):
    """An exam with shared rules and question-scoped official rules."""

    task_id: Identifier
    title: NonBlankText
    instructions: NonBlankText
    official_rules: tuple[Rule, ...]
    questions: Annotated[tuple[AtomicTask, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def _check_ids(self) -> Self:
        _require_unique((question.question_id for question in self.questions), "question_id")
        rule_ids = [rule.rule_id for rule in self.official_rules]
        rule_ids.extend(rule.rule_id for question in self.questions for rule in question.official_rules)
        _require_unique(rule_ids, "rule_id")
        return self


class ScopedRule(Contract):
    """A rule with task-wide scope when question_id is absent."""

    rule: Rule
    question_id: Identifier | None = None


class RuleSet(Contract):
    rule_set_id: Identifier
    version: Identifier
    task_id: Identifier
    kind: Literal["official", "teacher_private", "assistant_inferred"]
    teacher_id: Identifier | None = None
    rules: tuple[ScopedRule, ...]

    @model_validator(mode="after")
    def _check_ownership_and_ids(self) -> Self:
        if self.kind == "official" and self.teacher_id is not None:
            raise ValueError("official rule sets are task-owned")
        if self.kind != "official" and self.teacher_id is None:
            raise ValueError("a teacher_id is required for a teacher-scoped rule set")
        _require_unique((entry.rule.rule_id for entry in self.rules), "rule_id")
        return self

    def validate_for_task(self, task: GlobalTask) -> None:
        if self.task_id != task.task_id:
            raise ValueError(f"rule set references a different task_id: {self.task_id}")
        question_ids = {question.question_id for question in task.questions}
        for entry in self.rules:
            if entry.question_id is not None and entry.question_id not in question_ids:
                raise ValueError(f"rule references an unknown question_id: {entry.question_id}")


class Answer(Contract):
    answer_id: Identifier
    question_id: Identifier
    text: NonBlankText
    split: Literal["development", "held_out"]
    source_ref: Identifier | None = None
    parent_answer_id: Identifier | None = None


class LearnerGradingInput(Contract):
    """The official, assistant-visible inputs for a single answer."""

    task_id: Identifier
    instructions: NonBlankText
    official_rules: tuple[Rule, ...]
    question: AtomicTask
    answer_id: Identifier
    answer_text: NonBlankText


class DatasetContent(Contract):
    """The task and its answers, before import and publication metadata."""

    task: GlobalTask
    answers: tuple[Answer, ...]

    @model_validator(mode="after")
    def _check_answers(self) -> Self:
        _require_unique((answer.answer_id for answer in self.answers), "answer_id")
        answers_by_id = {answer.answer_id: answer for answer in self.answers}
        question_ids = {question.question_id for question in self.task.questions}
        for answer in self.answers:
            if answer.question_id not in question_ids:
                raise ValueError(
                    f"answer {answer.answer_id} references an unknown question_id: {answer.question_id}"
                )
            if answer.parent_answer_id is not None:
                parent = answers_by_id.get(answer.parent_answer_id)
                self._check_parent_answer(answer, parent)
        self._check_lineage()
        return self

    @staticmethod
    def _check_parent_answer(answer: Answer, parent: Answer | None) -> None:
        if parent is None:
            raise ValueError(f"answer {answer.answer_id} references an unknown parent_answer_id")
        if (answer.question_id, answer.split) != (parent.question_id, parent.split):
            raise ValueError(f"answer {answer.answer_id} must have the same question and split as its parent")

    def _check_lineage(self) -> None:
        parent_links = {
            answer.answer_id: answer.parent_answer_id
            for answer in self.answers
            if answer.parent_answer_id is not None
        }
        checked: set[str] = set()
        for answer_id in parent_links:
            chain: set[str] = set()
            current = answer_id
            while current in parent_links and current not in checked:
                if current in chain:
                    raise ValueError(f"cycle in parent_answer_id lineage at answer {current}")
                chain.add(current)
                current = parent_links[current]
            checked.update(chain)

    def learner_input(self, answer_id: str) -> LearnerGradingInput:
        """Project one selected answer and its official rubric into the grading view."""
        answer = next((answer for answer in self.answers if answer.answer_id == answer_id), None)
        if answer is None:
            raise ValueError(f"unknown answer_id: {answer_id}")
        question = next(
            question for question in self.task.questions if question.question_id == answer.question_id
        )
        return LearnerGradingInput(
            task_id=self.task.task_id,
            instructions=self.task.instructions,
            official_rules=self.task.official_rules,
            question=question,
            answer_id=answer.answer_id,
            answer_text=answer.text,
        )


class Grade(Contract):
    total: Score
    rationale: NonBlankText
    rule_ids: tuple[Identifier, ...]
    rubric_version: Identifier
    rule_set_version: Identifier | None = None
    model_request_id: Identifier | None = None

    @model_validator(mode="after")
    def _check_rule_ids(self) -> Self:
        _require_unique(self.rule_ids, "cited rule_id")
        return self

    def validate_for(self, question: AtomicTask, *, allowed_rule_ids: Collection[str]) -> None:
        """Check the grade against the caller's question and authorized rubric."""
        if self.total > question.max_score:
            raise ValueError(f"grade total exceeds max_score for {question.question_id}: {question.max_score}")
        unknown_rule_ids = set(self.rule_ids).difference(allowed_rule_ids)
        if unknown_rule_ids:
            raise ValueError(f"grade cites unavailable rule_ids: {', '.join(sorted(unknown_rule_ids))}")


class VisibleTeacherGrade(Contract):
    """A teacher's visible score and optional explanation."""

    total: Score
    rationale: NonBlankText | None = None


class TeacherResponse(Contract):
    request_id: Identifier


class AskQuestion(TeacherResponse):
    kind: Literal["ask"]
    text: NonBlankText


class ClarifyRule(TeacherResponse):
    kind: Literal["clarify"]
    text: NonBlankText


class ConfirmGrade(TeacherResponse):
    kind: Literal["confirm"]


class AcceptGrade(TeacherResponse):
    kind: Literal["accept"]


class OverrideGrade(TeacherResponse):
    kind: Literal["override"]
    total: Score
    rationale: NonBlankText | None = None


GradeDecision = Annotated[ConfirmGrade | AcceptGrade | OverrideGrade, Field(discriminator="kind")]
TeacherAction = Annotated[
    AskQuestion | ClarifyRule | ConfirmGrade | AcceptGrade | OverrideGrade,
    Field(discriminator="kind"),
]


class AssistantSuggested(Contract):
    kind: Literal["assistant_suggested"]
    actor: Literal["assistant"] = "assistant"
    grade: Grade


class TeacherOpened(Contract):
    kind: Literal["teacher_opened"]
    actor: Literal["teacher"] = "teacher"
    grade: VisibleTeacherGrade


class TeacherResponded(Contract):
    kind: Literal["teacher_responded"]
    actor: Literal["teacher"] = "teacher"
    action: TeacherAction


class GradeFinalized(Contract):
    kind: Literal["grade_finalized"]
    actor: Literal["workflow"] = "workflow"
    decision: GradeDecision
    grade: VisibleTeacherGrade

    @model_validator(mode="after")
    def _check_override(self) -> Self:
        if isinstance(self.decision, OverrideGrade) and self.grade.total != self.decision.total:
            raise ValueError("final grade does not match the teacher's override")
        return self


class CaseUnresolved(Contract):
    kind: Literal["case_unresolved"]
    actor: Literal["workflow"] = "workflow"
    reason: Literal["invalid_grade", "timeout", "turn_limit"]


class CaseEvent(Contract):
    schema_version: Literal[1] = 1
    run_id: Identifier
    case_id: Identifier
    operation_id: Identifier
    sequence: Annotated[int, Field(strict=True, ge=1)]
    occurred_at: AwareDatetime
    payload: Annotated[
        AssistantSuggested | TeacherOpened | TeacherResponded | GradeFinalized | CaseUnresolved,
        Field(discriminator="kind"),
    ]
