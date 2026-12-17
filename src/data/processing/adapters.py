"""Map pinned source columns into draft questions, answers, and reference labels."""

import csv
import hashlib
import json
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Literal, TextIO

from pyarrow.parquet import ParquetFile

from ..models import Rule, RuleParameter
from .records import Split

SourceFormat = Literal[
    "asag2024", "digiklausur", "jorgpt", "mohler", "engsaf", "sciarg_eu",
    "asap_2", "persuade_2", "mohler_v1", "mohler_v2",
]
RawRow = Mapping[str, object]


@dataclass(frozen=True)
class SourceRow:
    question_key: tuple[str | None, ...] | None
    prompt: str | None
    reference: str | None
    answer: str | None
    maximum: float | None
    scores: dict[str, float | None]
    split: Split | None = None
    answer_key: str | None = None
    source_question_key: str | None = None
    source_answer_key: str | None = None
    corpus: str | None = None
    upstream_split: str | None = None
    score_maxima: dict[str, float] = field(default_factory=dict)
    metadata: dict[str, RuleParameter | None] = field(default_factory=dict)
    official_rules: tuple[Rule, ...] = ()
    image_file: str | None = None
    source_material: str | None = None
    source_member: str | None = None


def stable_id(*parts: str | None) -> str:
    """Hash structured source keys so punctuation cannot cause ambiguous joins."""
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("expected text")
    return value if value.strip() else None


def key(row: RawRow, column: str) -> str:
    value = text(row[column])
    if value is None:
        raise ValueError(f"{column} is missing")
    return value


def number(value: object) -> float | None:
    if value is None or isinstance(value, str) and not value.strip():
        return None
    if not isinstance(value, (float, int, str)) or isinstance(value, bool):
        raise ValueError("expected a numeric source label")
    try:
        return float(value)
    except ValueError:
        raise ValueError("expected a numeric source label") from None


def scores(row: RawRow, *fields: str) -> dict[str, float | None]:
    return {column: number(row[column]) for column in fields}


def read_csv_rows(stream: TextIO, name: str) -> Iterator[RawRow]:
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames is None:
        raise ValueError(f"{name}: missing CSV header")
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"{name}: malformed CSV record at physical line {reader.line_num}")
        yield row


def read_rows(path: Path) -> Iterator[RawRow]:
    """Read CSV IDs as strings and stream Parquet batches or JSON Lines objects."""
    if path.suffix == ".parquet":
        with ParquetFile(path) as parquet:
            for batch in parquet.iter_batches():
                yield from batch.to_pylist()
    elif path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from read_csv_rows(stream, path.name)
    elif path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as stream:
            for ordinal, line in enumerate(stream, 1):
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"{path.name}: JSONL line {ordinal}: {error.msg}") from error
                if not isinstance(row, dict):
                    raise ValueError(f"{path.name}: JSONL line {ordinal}: expected an object")
                yield row
    else:
        raise ValueError(f"unsupported source file {path.name}")


def split_for(upstream: str) -> Split:
    splits: dict[str, Split] = {"train": "development", "validation": "held_out", "test": "held_out"}
    return splits[upstream]


def map_asag(row: RawRow, filename: str) -> SourceRow:
    prompt, reference = text(row["question"]), text(row["reference_answer"])
    corpus = key(row, "data_source")
    # No verified question IDs: do not merge missing prompts or conflicting references.
    question_key = ("prompt", corpus, prompt, reference) if prompt else None
    upstream = Path(filename).stem
    return SourceRow(
        question_key, prompt, reference, text(row["provided_answer"]), None,
        scores(row, "grade", "normalized_grade"), split=split_for(upstream),
        source_answer_key=str(row["index"]), corpus=corpus, upstream_split=upstream,
        score_maxima={"normalized_grade": 1}, metadata={"weight": number(row["weight"])},
    )


def map_digiklausur(row: RawRow, _: str) -> SourceRow:
    question = key(row, "question_id")
    return SourceRow(
        (question,), text(row["question"]), text(row["ref_answer"]), text(row["student_answer"]),
        2, scores(row, "grades_round"), source_question_key=question, score_maxima={"grades_round": 2},
    )


def map_jorgpt(row: RawRow, _: str) -> SourceRow:
    question, answer = key(row, "question_id"), key(row, "entry_id")
    learner = text(row["student_anom_id"])
    split: Split | None = None
    if learner is not None:
        split = "held_out" if int(stable_id("jorgpt-split-v1", learner), 16) % 5 == 0 else "development"
    labels = scores(row, "teacher_grade", "deepseek_grade", "qwen_grade", "gemini_grade", "judge_grade")
    metadata: dict[str, RuleParameter | None] = {
        column: text(row[column])
        for column in (
            "teacher_feedback", "teacher_corrected", "teacher_corrected_at", "judge_status",
            "deepseek_raw_json", "qwen_raw_json", "gemini_raw_json", "judge_raw_json",
        )
    }
    return SourceRow(
        (question,), text(row["question_text"]), text(row["ideal_answer"]), text(row["student_answer"]),
        10, labels, split=split, answer_key=answer, source_question_key=question, source_answer_key=answer,
        score_maxima=dict.fromkeys(labels, 10), metadata=metadata,
    )


def map_mohler(row: RawRow, _: str) -> SourceRow:
    answer = key(row, "id")
    question, separator, suffix = answer.rpartition(".")
    exercise = question.split(".", 1)[0]
    if not separator or not suffix or exercise not in {f"E{i:02}" for i in range(1, 13)}:
        raise ValueError("unrecognized Mohler response ID")
    maximum = 10 if exercise in {"E11", "E12"} else 5
    return SourceRow(
        (question,), text(row["question"]), text(row["instructor_answer"]), text(row["student_answer"]),
        maximum, scores(row, "score_grader_1", "score_grader_2", "score_avg"),
        answer_key=answer, source_question_key=question, source_answer_key=answer,
        score_maxima={"score_grader_1": maximum, "score_grader_2": maximum, "score_avg": 5},
    )


def map_engsaf(row: RawRow, filename: str) -> SourceRow:
    prompt, reference = text(row["question"]), text(row["reference_answer"])
    question_key = ("prompt", prompt, reference) if prompt else None
    upstream = Path(filename).stem
    return SourceRow(
        question_key, prompt, reference, text(row["student_answer"]), None, scores(row, "score"),
        split=split_for(upstream), upstream_split=upstream, score_maxima={"score": 2},
        metadata={"mark_scheme": text(row["mark_scheme"]), "synthetic_rationale": text(row["rationale"])},
    )


def map_sciarg_eu(row: RawRow, _: str) -> SourceRow:
    question, answer = key(row, "question_id"), key(row, "response_id")
    rubric_id, label = key(row, "rubric_id"), key(row, "label")
    rubric, guidance = row["rubric"], row.get("rubric_guidance", {})
    if not isinstance(rubric, list) or len(rubric) < 2 or not isinstance(guidance, dict):
        raise ValueError("expected rubric levels and per-label coding guidance")

    ranks: dict[str, int] = {}
    rules: list[Rule] = []
    for level in rubric:
        if not isinstance(level, dict):
            raise ValueError("expected a rubric level object")
        level_label, rank = key(level, "label"), level["ordinal_rank"]
        if type(rank) is not int or rank < 0 or level_label in ranks or rank in ranks.values():
            raise ValueError("rubric levels need distinct labels and nonnegative integer ranks")
        ranks[level_label] = rank
        notes = guidance.get(level_label, [])
        if not isinstance(notes, list) or not all(isinstance(note, str) for note in notes):
            raise ValueError("expected a list of coding guidance strings for a rubric level")
        parameters: dict[str, RuleParameter] = {"label": level_label, "ordinal_rank": rank}
        if notes:
            parameters["coding_guidance"] = "\n".join(notes)
        # Some items share a rubric, but rule IDs must be unique within an exam.
        rules.append(Rule(
            rule_id=f"r-{stable_id(question, rubric_id, level_label)}", target_key=rubric_id,
            text=key(level, "description"), parameters=parameters,
        ))
    if label not in ranks or guidance.keys() - ranks.keys():
        raise ValueError("instructor label or guidance does not match a published rubric level")

    requires_image = row["requires_image"]
    image_path = text(row.get("image_path"))
    if not isinstance(requires_image, bool) or requires_image != (image_path is not None):
        raise ValueError("requires_image does not match the presence of image_path")
    metadata: dict[str, RuleParameter | None] = {
        field: text(row.get(field)) for field in (
            "question_group_id", "language", "instructor_comment", "academic_year", "assessment_phase",
            "group_type", "context_rating", "figure_id",
        )
    }
    metadata.update(rubric_id=rubric_id, instructor_label=label)
    return SourceRow(
        (question,), key(row, "question"), None, text(row["student_answer"]),
        None, {"instructor_ordinal_rank": ranks[label]}, answer_key=answer,
        source_question_key=question, source_answer_key=answer, corpus=key(row, "topic"),
        score_maxima={"instructor_ordinal_rank": max(ranks.values())}, metadata=metadata,
        official_rules=tuple(rules), image_file=PurePosixPath(image_path).name if image_path else None,
    )


ADAPTERS: dict[SourceFormat, Callable[[RawRow, str], SourceRow]] = {
    "asag2024": map_asag,
    "digiklausur": map_digiklausur,
    "jorgpt": map_jorgpt,
    "mohler": map_mohler,
    "engsaf": map_engsaf,
    "sciarg_eu": map_sciarg_eu,
}
