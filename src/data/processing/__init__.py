"""Normalize pinned raw releases into versioned local drafts."""

import csv
import hashlib
import json
from collections.abc import Iterator, Sequence
from pathlib import Path
from tarfile import TarError
from tempfile import TemporaryDirectory
from typing import Annotated, Literal, Self
from zipfile import BadZipFile

from pydantic import BaseModel, Field, StringConstraints, model_validator

from ..models import DatasetRef, Record, Text
from .adapters import ADAPTERS, SourceFormat, read_rows, stable_id
from .archives import ARCHIVE_READERS, LocatedRow
from .records import DatasetDraft, DraftAnswer, DraftExam, DraftQuestion, ReferenceRecord, ReferenceSet

Segment = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class RawFile(BaseModel):
    sha256: Digest
    role: Literal["responses", "asset"] = "responses"


class RawSource(BaseModel):
    schema_version: Literal[1]
    source_kind: Literal["external", "archive"]
    format: SourceFormat
    dataset_id: Segment
    source_revision: Segment
    title: Text
    licence: str | None = None
    files: Annotated[dict[Segment, RawFile], Field(min_length=1)]

    @model_validator(mode="after")
    def check_format(self) -> Self:
        formats = ARCHIVE_READERS if self.source_kind == "archive" else ADAPTERS
        if self.format not in formats:
            raise ValueError(f"format {self.format!r} is not supported for {self.source_kind} sources")
        return self


class ProcessedDataset(Record):
    dataset: DatasetRef
    directory: Path
    questions: int
    answers: int


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _source_rows(source: RawSource, inputs: dict[str, Path]) -> Iterator[LocatedRow]:
    if source.source_kind == "archive":
        yield from ARCHIVE_READERS[source.format](inputs)
        return
    adapter = ADAPTERS[source.format]
    for filename, path in inputs.items():
        if source.files[filename].role == "asset":
            continue
        # DigiKlausur's matrix has no verified join to the response export.
        if source.format == "digiklausur" and filename == "grades.csv":
            continue
        for ordinal, raw in enumerate(read_rows(path), 1):
            try:
                yield filename, ordinal, adapter(raw, filename)
            except (KeyError, ValueError) as error:
                raise ValueError(f"{filename}: source record {ordinal}: {error}") from error


def _convert(source: RawSource, inputs: dict[str, Path]) -> tuple[DatasetDraft, ReferenceSet]:
    dataset = DatasetRef(dataset_id=source.dataset_id, version=source.source_revision)
    questions: dict[str, DraftQuestion] = {}
    answers: list[DraftAnswer] = []
    references: dict[str, ReferenceRecord] = {}
    assets = {name for name, asset in source.files.items() if asset.role == "asset"}
    for filename, ordinal, row in _source_rows(source, inputs):
        try:
            if row.image_file is not None and row.image_file not in assets:
                raise ValueError(f"required image {row.image_file!r} is not a declared raw asset")
            location = ("row", dataset.version, filename, str(ordinal))
            answer_key = ("key", row.answer_key) if row.answer_key is not None else location
            question_key = row.question_key if row.question_key is not None else location
            question_id = f"q-{stable_id(dataset.dataset_id, *question_key)}"
            answer_id = f"a-{stable_id(dataset.dataset_id, *answer_key)}"
            question = DraftQuestion(
                question_id=question_id, prompt=row.prompt, max_score=row.maximum, reference_answer=row.reference,
                official_rules=row.official_rules, image_file=row.image_file, source_material=row.source_material,
            )
            if questions.setdefault(question_id, question) != question:
                raise ValueError("conflicting question fields for the same source key")
            if answer_id in references:
                raise ValueError("duplicate source response ID")
            answers.append(DraftAnswer(
                answer_id=answer_id, question_id=question_id, text=row.answer, split=row.split,
            ))
            references[answer_id] = ReferenceRecord(
                question_id=question_id, source_file=filename, source_row=ordinal, source_member=row.source_member,
                source_question_key=row.source_question_key, source_answer_key=row.source_answer_key,
                corpus=row.corpus, upstream_split=row.upstream_split,
                scores=row.scores, score_maxima=row.score_maxima, metadata=row.metadata,
            )
        except (KeyError, ValueError) as error:
            raise ValueError(f"{filename}: source record {ordinal}: {error}") from error
    if not answers:
        raise ValueError("no answer records in the raw release")
    draft = DatasetDraft(
        status="draft", dataset=dataset, answers=tuple(answers),
        exam=DraftExam(exam_id=dataset.dataset_id, name=source.title, questions=tuple(questions.values())),
    )
    labels = ReferenceSet(dataset=dataset, by_answer_id=references)
    labels.validate_for(draft)
    return draft, labels


def _publish(
    destination: Path, manifest: dict[str, object], draft: DatasetDraft, references: ReferenceSet,
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with TemporaryDirectory(dir=destination.parent) as directory:
        staging = Path(directory) / "bundle"
        staging.mkdir(mode=0o700)
        labels = staging / "restricted" / "references.json"
        labels.parent.mkdir(mode=0o700)
        (staging / "dataset.json").write_text(draft.model_dump_json(indent=2) + "\n", encoding="utf-8")
        labels.write_text(references.model_dump_json(indent=2) + "\n", encoding="utf-8")
        # Pin the normalized files as well as the raw source hashes.
        manifest["output_sha256"] = {
            name: _digest(staging / name) for name in ("dataset.json", "restricted/references.json")
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        if destination.exists():
            files = ("manifest.json", "dataset.json", "restricted/references.json")
            if all((destination / name).is_file() and _digest(destination / name) == _digest(staging / name)
                   for name in files):
                return
            raise FileExistsError(f"refusing to replace changed draft {destination}; use another --output-root")
        staging.rename(destination)


def process_dataset(
    manifest_path: Path, raw_root: Path, output_root: Path, *, archive_root: Path | None = None,
) -> ProcessedDataset:
    """Verify, convert, and publish one pinned raw release without modifying it."""
    manifest_bytes = manifest_path.read_bytes()
    source = RawSource.model_validate_json(manifest_bytes)
    if source.dataset_id != manifest_path.parent.name:
        raise ValueError(f"manifest dataset_id does not match its directory: {manifest_path}")
    input_root = (archive_root or raw_root.with_name("archives")) if source.source_kind == "archive" else raw_root
    release = input_root / source.dataset_id / source.source_revision
    inputs = {name: release / name for name in sorted(source.files)}
    for name, path in inputs.items():
        if _digest(path) != source.files[name].sha256:
            raise ValueError(f"SHA-256 mismatch for raw file {path}")
    try:
        draft, references = _convert(source, inputs)
    except csv.Error as error:
        raise ValueError(f"{source.dataset_id}: invalid CSV: {error}") from error
    except (BadZipFile, TarError) as error:
        raise ValueError(f"{source.dataset_id}: invalid archive: {error}") from error
    questions = draft.exam.questions
    manifest: dict[str, object] = {
        "schema_version": 1,
        "status": "draft",
        "dataset": draft.dataset.model_dump(),
        "exam_id": draft.exam.exam_id,
        "source_format": source.format,
        "source_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "licence": source.licence,
        "raw_sha256": {name: source.files[name].sha256 for name in inputs},
        "counts": {"questions": len(questions), "answers": len(draft.answers)},
        "review": {
            "missing_prompt": [q.question_id for q in questions if q.prompt is None],
            "missing_max_score": [q.question_id for q in questions if q.max_score is None],
            "missing_reference_answer": [q.question_id for q in questions if q.reference_answer is None],
            "missing_answer_text": [a.answer_id for a in draft.answers if a.text is None],
            "unassigned_split": [a.answer_id for a in draft.answers if a.split is None],
        },
    }
    destination = output_root / source.dataset_id / source.source_revision
    _publish(destination, manifest, draft, references)
    return ProcessedDataset(
        dataset=draft.dataset, directory=destination, questions=len(questions), answers=len(draft.answers),
    )


def process_available(
    manifests_root: Path, raw_root: Path, output_root: Path, dataset_ids: Sequence[str] = (),
    *, archive_root: Path | None = None,
) -> Iterator[ProcessedDataset]:
    """Process present raw directories; opt-in archives require an explicit selection."""
    manifests = {path.parent.name: path for path in manifests_root.glob("*/source.json")}
    selected = tuple(dict.fromkeys(dataset_ids)) or tuple(
        sorted(path.name for path in raw_root.iterdir() if path.is_dir())
    )
    if not selected:
        raise ValueError(f"no raw dataset directories in {raw_root}")
    for dataset_id in selected:
        if dataset_id not in manifests:
            raise ValueError(f"no source manifest for raw dataset {dataset_id!r} in {manifests_root}")
    for dataset_id in selected:
        yield process_dataset(manifests[dataset_id], raw_root, output_root, archive_root=archive_root)
