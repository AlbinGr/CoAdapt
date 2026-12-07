"""Prepare reviewable grading drafts and publish explicitly approved snapshots."""

import json
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import TypeAdapter, ValidationError
from tqdm import tqdm

from coadapt.contracts import DatasetContent
from coadapt.dataset_sources import Segment, Source, fetch, read_jsonl, sha256, source_rows, text_or_none

SNAPSHOT_FILES = ("exam.json", "answers.jsonl")


def _segment(value: str) -> str:
    return TypeAdapter(Segment).validate_python(value)


def data_home(override: Path | None = None) -> Path:
    local = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share"))
    return (override or Path(os.environ.get("COADAPT_HOME", local / "coadapt"))).resolve()


def read_source(path: Path) -> Source:
    return Source.model_validate_json(path.read_bytes())


def _read_json(path: Path) -> dict:
    return json.loads(path.read_bytes())


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def _write_jsonl(path: Path, records) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")


def _store_sidecar(target: Path, records) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        candidate = Path(temp) / target.name
        _write_jsonl(candidate, records)
        digest = sha256(candidate)
        try:
            os.link(candidate, target)
        except FileExistsError:
            if sha256(target) != digest:
                raise ValueError(f"conflicting reference file: {target}")
    return digest


def import_source(path: Path, home: Path, supplied: Path | None = None) -> Path:
    source = read_source(path)
    target = home / "drafts" / source.dataset_id / source.source_revision
    if target.exists():
        if _read_json(target / "manifest.json")["source_manifest_sha256"] != sha256(path):
            raise ValueError("source manifest changed under an existing draft revision")
        return target
    if source.format == "exam_jsonl_v1":
        files = {key: path.parent / name for key, name in source.files.items() if isinstance(name, str)}
        exam = _read_json(files["exam"])
        answers = list(tqdm(read_jsonl(files["answers"]), desc="Process synthetic proofs", unit="row", disable=None))
        for field in ("task_id", "title", "instructions", "official_rules"):
            exam.setdefault(field, None)
        for question in exam["questions"]:
            for field in ("question_id", "prompt", "max_score", "reference_answer", "official_rules"):
                question.setdefault(field, None)
        for answer in answers:
            for field in ("answer_id", "question_id", "text", "split", "source_ref", "parent_answer_id"):
                answer.setdefault(field, None)
        reference_digest = None
    else:
        files = fetch(source, home, supplied)
        exam, answers, references = _external_draft(source, files)
        reference_digest = _store_sidecar(_draft_references(home, source.dataset_id, source.source_revision), references)
    manifest = {
        "schema_version": 1, "dataset_id": source.dataset_id, "source_revision": source.source_revision,
        "status": "draft", "source_kind": source.source_kind, "licence": source.licence,
        "source_manifest_sha256": sha256(path), "format": source.format,
        "source_files": {file.name: sha256(file) for file in files.values()},
        "restricted_reference_sha256": reference_digest,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir()
        _write_json(bundle / "manifest.json", manifest)
        _write_json(bundle / "exam.json", exam)
        _write_jsonl(bundle / "answers.jsonl", answers)
        _write_jsonl(bundle / "review.jsonl", readiness_issues(exam, answers))
        bundle.rename(target)
    return target


def _external_draft(source: Source, files: dict[str, Path]):
    questions, answers, references = {}, [], []
    conflicting_references = set()
    for question, answer, reference in source_rows(source, files):
        key = question["question_id"]
        if key in questions and questions[key]["reference_answer"] != question["reference_answer"]:
            conflicting_references.add(key)
        questions.setdefault(key, question)
        answers.append(answer)
        references.append(reference)
    for key in conflicting_references:
        questions[key]["reference_answer"] = None
    exam = {
        "task_id": source.dataset_id, "title": source.title, "instructions": None,
        "official_rules": None, "questions": list(questions.values()),
    }
    return exam, answers, references


def _draft_references(home: Path, dataset: str, revision: str) -> Path:
    return home / "restricted" / "evaluation" / dataset / "drafts" / revision / "references.jsonl"


def readiness_issues(exam: dict, answers: list[dict]):
    for field in ("task_id", "title", "instructions", "official_rules"):
        if exam.get(field) is None:
            yield {"item_id": exam.get("task_id"), "field": field, "reason": "missing"}
    question_ids = Counter(question["question_id"] for question in exam["questions"])
    for question in exam["questions"]:
        if question_ids[question["question_id"]] > 1:
            yield {"item_id": question["question_id"], "field": "question_id", "reason": "duplicate"}
        for field in ("question_id", "prompt", "max_score", "reference_answer", "official_rules"):
            if question.get(field) is None:
                reason = "optional" if field == "reference_answer" else "missing"
                yield {"item_id": question["question_id"], "field": field, "reason": reason}
        if question.get("official_rules") == [] and exam.get("official_rules") == []:
            yield {"item_id": question["question_id"], "field": "official_rules", "reason": "rubric_required"}
    splits = {}
    answer_ids = Counter(answer["answer_id"] for answer in answers)
    for answer in answers:
        if answer_ids[answer["answer_id"]] > 1:
            yield {"item_id": answer["answer_id"], "field": "answer_id", "reason": "duplicate"}
        if answer["question_id"] is not None and answer["question_id"] not in question_ids:
            yield {"item_id": answer["answer_id"], "field": "question_id", "reason": "unknown_question"}
        for field in ("answer_id", "question_id", "text", "split"):
            if answer.get(field) is None:
                yield {"item_id": answer["answer_id"], "field": field, "reason": "missing"}
        text, split = answer.get("text"), answer.get("split")
        if text and split:
            key = (answer["question_id"], " ".join(text.split()).casefold())
            if key in splits and splits[key] != split:
                yield {"item_id": answer["answer_id"], "field": "split", "reason": "cross_split_duplicate"}
            splits.setdefault(key, split)


def check_draft(draft: Path) -> list[dict]:
    if _read_json(draft / "manifest.json").get("status") != "draft":
        raise ValueError("check requires a draft")
    issues = list(readiness_issues(_read_json(draft / "exam.json"), list(read_jsonl(draft / "answers.jsonl"))))
    _write_jsonl(draft / "review.jsonl", issues)
    return issues


def approve_draft(
    draft: Path, home: Path, version: str, reviewer: str, rights: str | None = None,
) -> Path:
    if not reviewer.strip():
        raise ValueError("approval requires a reviewer")
    version = _segment(version)
    if version == "drafts":
        raise ValueError("drafts is reserved for unpublished references")
    manifest = _read_json(draft / "manifest.json")
    if manifest.get("status") != "draft":
        raise ValueError("approval requires a draft")
    dataset = _segment(manifest["dataset_id"])
    revision = _segment(manifest["source_revision"])
    if manifest["source_kind"] == "external" and not (rights and rights.strip()):
        raise ValueError("external approval requires a documented data-use decision passed with --rights")
    exam, answers = _read_json(draft / "exam.json"), list(read_jsonl(draft / "answers.jsonl"))
    issues = Counter(issue["reason"] for issue in readiness_issues(exam, answers) if issue["reason"] != "optional")
    if issues:
        raise ValueError(f"draft requires review before approval: {dict(issues)}")
    content = DatasetContent.model_validate({"task": exam, "answers": answers})
    if not content.answers:
        raise ValueError("a snapshot requires at least one answer")
    destination = home / "datasets" / dataset / version
    if destination.exists():
        raise ValueError(f"snapshot already exists: {destination}")
    reference_digest = manifest["restricted_reference_sha256"]
    if reference_digest is not None:
        source_refs = _draft_references(home, dataset, revision)
        if sha256(source_refs) != reference_digest:
            raise ValueError("draft references failed checksum verification")
        selected = {answer.answer_id for answer in content.answers}
        references = (row for row in read_jsonl(source_refs) if row["answer_id"] in selected)
        target_refs = home / "restricted" / "evaluation" / dataset / version / "references.jsonl"
        reference_digest = _store_sidecar(target_refs, references)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir()
        _write_json(bundle / "exam.json", content.task.model_dump(mode="json"))
        _write_jsonl(bundle / "answers.jsonl", (answer.model_dump(mode="json") for answer in content.answers))
        _write_json(bundle / "manifest.json", {
            **manifest, "status": "approved", "version": version, "reviewer": reviewer, "rights": rights,
            "file_sha256": {name: sha256(bundle / name) for name in SNAPSHOT_FILES},
            "restricted_reference_sha256": reference_digest,
        })
        bundle.rename(destination)
    return destination


def load_snapshot(snapshot: Path) -> DatasetContent:
    manifest = _read_json(snapshot / "manifest.json")
    if manifest.get("status") != "approved":
        raise ValueError("grading requires an approved snapshot")
    for name in SNAPSHOT_FILES:
        if sha256(snapshot / name) != manifest["file_sha256"].get(name):
            raise ValueError(f"snapshot checksum mismatch for {name}")
    return DatasetContent.model_validate({
        "task": _read_json(snapshot / "exam.json"),
        "answers": list(read_jsonl(snapshot / "answers.jsonl")),
    })
