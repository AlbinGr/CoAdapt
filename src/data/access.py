"""Read the JSON/JSONL source format and query validated exam data."""

from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from pydantic import BaseModel, StringConstraints, ValidationError

from .models import Answer, DatasetContent, DatasetRef, Exam, Identifier, LearnerInput, Question, Record

# Source payloads are named relative to the manifest, without path components.
Filename = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")]


class SourceFiles(Record):
    """The two payload filenames next to the source manifest."""

    exam: Filename
    answers: Filename


class ExamSource(BaseModel):
    """The manifest fields needed for reading; other provenance fields are ignored."""

    schema_version: Literal[1]
    format: Literal["exam_jsonl_v1"]
    dataset_id: Identifier
    source_revision: Identifier
    files: SourceFiles


def _read_answers(path: Path) -> Iterator[Answer]:
    """Decode nonblank JSONL rows, preserving their physical line numbers in errors."""

    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield Answer.model_validate_json(line)
                except ValidationError as error:
                    raise ValueError(f"{path}:{number}: {error}") from error


def read_source(path: Path) -> DatasetContent:
    """Read a v1 source and validate links after both payloads are available.

    This reads the source revision, not an approved, hash-verified snapshot.
    It never loads grades.
    """
    try:
        source = ExamSource.model_validate_json(path.read_bytes())
    except ValidationError as error:
        raise ValueError(f"{path}: {error}") from error
    exam_path = path.parent / source.files.exam
    try:
        exam = Exam.model_validate_json(exam_path.read_bytes())
    except ValidationError as error:
        raise ValueError(f"{exam_path}: {error}") from error
    answers = tuple(_read_answers(path.parent / source.files.answers))
    try:
        return DatasetContent(
            dataset=DatasetRef(dataset_id=source.dataset_id, version=source.source_revision),
            exam=exam,
            answers=answers,
        )
    except ValidationError as error:
        raise ValueError(f"{path}: {error}") from error


class QuestionRow(TypedDict):
    """One text-free summary row with answer counts by split."""

    question_id: str
    max_score: float
    has_reference_answer: bool
    question_rules: int
    criteria: int
    development: int
    held_out: int


class DatasetView:
    """Indexed lookups and flat, text-free rows for a notebook or local workbench."""

    def __init__(self, content: DatasetContent) -> None:
        """Build ID and question-to-answer indexes once from validated content."""

        self._content = content
        self._questions = {question.question_id: question for question in content.exam.questions}
        self._answers = {answer.answer_id: answer for answer in content.answers}
        grouped: defaultdict[str, list[Answer]] = defaultdict(list)
        for answer in content.answers:
            grouped[answer.question_id].append(answer)
        self._grouped_answers = {key: tuple(answers) for key, answers in grouped.items()}

    def question(self, question_id: str) -> Question:
        """Find a question by ID or raise ``KeyError``."""

        question = self._questions.get(question_id)
        if question is None:
            raise KeyError(f"unknown question_id: {question_id}")
        return question

    def answer(self, answer_id: str) -> Answer:
        """Find an answer by ID or raise ``KeyError``."""

        answer = self._answers.get(answer_id)
        if answer is None:
            raise KeyError(f"unknown answer_id: {answer_id}")
        return answer

    def answers_for_question(self, question_id: str) -> tuple[Answer, ...]:
        """Return submissions in source order, distinguishing empty from unknown."""

        self.question(question_id)
        return self._grouped_answers.get(question_id, ())

    def learner_input(self, answer_id: str) -> LearnerInput:
        """Select official context and answer text, not split or audit metadata."""

        exam = self._content.exam
        answer = self.answer(answer_id)
        question = self.question(answer.question_id)
        return LearnerInput(
            exam_id=exam.exam_id,
            instructions=exam.instructions,
            official_rules=exam.official_rules,
            effective_criteria=exam.criteria_for(question),
            question=question,
            answer_id=answer.answer_id,
            answer_text=answer.text,
        )

    def question_rows(self, question_id: str | None = None) -> list[QuestionRow]:
        """Summarize one question or all questions in exam order."""

        exam = self._content.exam
        questions = exam.questions if question_id is None else (self.question(question_id),)
        rows: list[QuestionRow] = []
        for question in questions:
            answers = self.answers_for_question(question.question_id)
            development = sum(answer.split == "development" for answer in answers)
            rows.append(QuestionRow(
                question_id=question.question_id,
                max_score=question.max_score,
                has_reference_answer=question.reference_answer is not None,
                question_rules=len(question.official_rules),
                criteria=len(exam.criteria_for(question)),
                development=development,
                held_out=len(answers) - development,
            ))
        return rows
