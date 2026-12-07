"""Pinned file retrieval and source-specific grading field mappings."""

import csv
import hashlib
import json
import math
import os
from collections.abc import Iterator
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal
from urllib.parse import urlsplit
from urllib.request import urlopen

import pyarrow.parquet as parquet
from pydantic import BaseModel, Field, StringConstraints, model_validator
from tqdm import tqdm

Segment = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$")]


class Asset(BaseModel):
    url: str | None = None
    sha256: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]


class Source(BaseModel):
    schema_version: Literal[1]
    dataset_id: Segment
    source_revision: Segment
    format: Literal["exam_jsonl_v1", "jorgpt", "asag2024", "mohler", "digiklausur", "engsaf"]
    source_kind: Literal["synthetic", "external"]
    title: str | None = None
    licence: str | None = None
    files: Annotated[dict[Segment, str | Asset], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_assets(self):
        if self.format == "exam_jsonl_v1":
            if self.source_kind != "synthetic" or self.files.keys() != {"exam", "answers"}:
                raise ValueError("the synthetic source requires exam and answers files")
            for asset in self.files.values():
                if not isinstance(asset, str) or Path(asset).name != asset or asset in {".", ".."}:
                    raise ValueError("synthetic source paths must be local filenames")
        else:
            if self.source_kind != "external":
                raise ValueError("external formats require an external source")
            for asset in self.files.values():
                if not isinstance(asset, Asset) or (asset.url and urlsplit(asset.url).scheme != "https"):
                    raise ValueError("external assets require a SHA-256 and an HTTPS URL or local file")
        return self


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(source: Source, home: Path, supplied: Path | None = None) -> dict[str, Path]:
    destination = home / "raw" / source.dataset_id / source.source_revision
    destination.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, asset in source.files.items():
        if not isinstance(asset, Asset):
            raise ValueError("fetch requires an external source")
        path = destination / name
        if not path.exists():
            _fetch_asset(path, asset, supplied)
        if sha256(path) != asset.sha256:
            raise ValueError(f"checksum mismatch for {path}")
        files[name] = path
    return files


def _fetch_asset(path: Path, asset: Asset, supplied: Path | None) -> None:
    if supplied is not None:
        local = supplied / path.name
        stream = local.open("rb")
        size = local.stat().st_size
    elif asset.url is not None:
        stream = urlopen(asset.url, timeout=60)
        length = stream.headers.get("Content-Length")
        size = int(length) if length else None
    else:
        raise ValueError(f"{path.name} requires authorized local files passed with --files")
    temp_path = None
    try:
        with stream, NamedTemporaryFile(dir=path.parent, delete=False) as output:
            temp_path = Path(output.name)
            with tqdm(total=size, unit="B", unit_scale=True, desc=f"Fetch {path.name}", disable=None) as bar:
                for chunk in iter(lambda: stream.read(256 * 1024), b""):
                    output.write(chunk)
                    bar.update(len(chunk))
        if sha256(temp_path) != asset.sha256:
            raise ValueError(f"checksum mismatch for {path.name}")
        os.replace(temp_path, path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def read_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def _rows(path: Path) -> Iterator[dict]:
    if path.suffix == ".parquet":
        table = parquet.ParquetFile(path)
        with tqdm(total=table.metadata.num_rows, desc=f"Process {path.name}", unit="row", disable=None) as bar:
            for batch in table.iter_batches():
                yield from batch.to_pylist()
                bar.update(batch.num_rows)
    else:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            total = sum(1 for _ in csv.DictReader(stream))
            stream.seek(0)
            yield from tqdm(csv.DictReader(stream), total=total, desc=f"Process {path.name}", unit="row", disable=None)


def text_or_none(value: str | None) -> str | None:
    return value if value is not None and value.strip() else None


def number_or_none(value) -> float | None:
    if value is None or value == "":
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def stable_id(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def source_rows(source: Source, paths: dict[str, Path]):
    for name, path in paths.items():
        # This matrix has no verified join key in the flat DigiKlausur export.
        if source.format == "digiklausur" and name == "grades.csv":
            continue
        for index, row in enumerate(_rows(path), 1):
            yield _map_row(source, name, index, row)


def _map_row(source: Source, name: str, index: int, row: dict) -> tuple[dict, dict, dict]:
    format = source.format
    location = f"{name}:{index}"
    split = None
    corpus = None
    maximum = None
    prompt = row.get("question")
    reference = row.get("reference_answer")
    response = row.get("student_answer")
    question_key = row.get("question_id") or text_or_none(prompt) or location
    answer_key = location
    label_fields = ()
    upstream_split = Path(name).stem if format in {"asag2024", "engsaf"} else None
    if upstream_split is not None:
        split = {"train": "development", "validation": "held_out", "test": "held_out"}[upstream_split]
    if format == "jorgpt":
        prompt, reference = row["question_text"], row["ideal_answer"]
        question_key = row["question_id"] or location
        answer_key = row["entry_id"] or location
        maximum = 10
        learner = text_or_none(row["student_anom_id"])
        if learner is not None:
            split = "held_out" if int(stable_id("jorgpt-split-v1", learner), 16) % 5 == 0 else "development"
        label_fields = ("teacher_grade", "deepseek_grade", "qwen_grade", "gemini_grade", "judge_grade")
    elif format == "asag2024":
        corpus = row["data_source"]
        response = row["provided_answer"]
        question_key = f"{corpus}:{question_key}"
        label_fields = ("grade", "normalized_grade", "weight")
    elif format == "mohler":
        answer_key = row["id"]
        question_key = answer_key.rsplit(".", 1)[0]
        reference = row["instructor_answer"]
        maximum = 10 if question_key.startswith(("E11.", "E12.")) else 5
        label_fields = ("score_grader_1", "score_grader_2", "score_avg")
    elif format == "digiklausur":
        reference = row["ref_answer"]
        maximum = 2
        label_fields = ("grades_round",)
    elif format == "engsaf":
        maximum = 2
        label_fields = ("score",)
    question_id = f"q-{stable_id(source.dataset_id, question_key)}"
    answer_id = f"a-{stable_id(source.dataset_id, answer_key)}"
    question = {
        "question_id": question_id, "prompt": text_or_none(prompt), "max_score": maximum,
        "reference_answer": text_or_none(reference), "official_rules": None,
    }
    answer = {
        "answer_id": answer_id, "question_id": question_id, "text": text_or_none(response),
        "split": split, "source_ref": f"row-{stable_id(source.dataset_id, location)}", "parent_answer_id": None,
    }
    reference_record = {
        "answer_id": answer_id, "source_file_row": location, "source_question_key": question_key if format in {"jorgpt", "mohler", "digiklausur"} else None,
        "source_answer_key": answer_key, "data_source": corpus, "upstream_split": upstream_split,
        "scores": {field: number_or_none(row.get(field)) for field in label_fields},
    }
    if format == "jorgpt":
        fields = (
            "teacher_feedback", "teacher_corrected", "teacher_corrected_at", "judge_status",
            "deepseek_raw_json", "qwen_raw_json", "gemini_raw_json", "judge_raw_json",
        )
        reference_record.update({field: text_or_none(row.get(field)) for field in fields})
    if format == "engsaf":
        reference_record.update(synthetic_rationale=text_or_none(row.get("rationale")),
                                mark_scheme=text_or_none(row.get("mark_scheme")))
    return question, answer, reference_record
