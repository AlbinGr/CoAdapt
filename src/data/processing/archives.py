"""Normalize author-hosted essay and Mohler releases without extracting archives."""

import re
import tarfile
from collections.abc import Callable, Iterator
from dataclasses import replace
from io import TextIOWrapper
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from ..models import RuleParameter
from .adapters import (
    RawRow, SourceFormat, SourceRow, key, map_mohler, number, read_csv_rows, read_rows, split_for, stable_id, text,
)

LocatedRow = tuple[str, int, SourceRow]


def _prompt_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def _essay_csv(path: Path, password: bytes) -> Iterator[tuple[str | None, RawRow]]:
    if path.suffix == ".csv":
        for row in read_rows(path):
            yield None, row
        return
    member = f"{path.stem}.csv"
    with ZipFile(path) as archive:
        try:
            body = archive.open(member, pwd=password)
        except RuntimeError as error:
            raise ValueError(f"{path.name}: cannot open {member}: {error}") from error
        with TextIOWrapper(body, encoding="utf-8-sig", newline="") as stream:
            for row in read_csv_rows(stream, f"{path.name}:{member}"):
                yield member, row


def _essay_records(paths: dict[str, Path], *, persuade: bool) -> Iterator[LocatedRow]:
    if persuade:
        prefix = "persuade_corpus_2.0"
        train, test = f"{prefix}_train.csv", f"{prefix}_test.zip"
        # The release READMEs publish these passwords for all readers.
        password = b"persuade_test"
        score_field, split_field = "holistic_essay_score", "competition_set"
        pdf_assets: dict[str, str] = {}
    else:
        train, test = "ASAP_2_Final_github_train.zip", "ASAP_2_Final_github_test.zip"
        password = b"asap2_test"
        score_field, split_field = "score", "set"
        asset = "ASAP_2_source_texts.zip"
        with ZipFile(paths[asset]) as archive:
            pdf_assets = {
                _prompt_slug(re.sub(r"^(?:IN|FL)\d+_", "", PurePosixPath(name).stem)): f"{asset}:{name}"
                for name in archive.namelist() if name.startswith("ASAP2_source-texts/") and name.endswith(".pdf")
            }

    essays: dict[tuple[str, str], tuple[str, int, SourceRow]] = {}
    prompts: dict[str, str] = {}
    materials: dict[str, str] = {}
    overlapping_ids: set[str] = set()
    for upstream, filename in (("train", train), ("test", test)):
        for ordinal, (member, raw) in enumerate(_essay_csv(paths[filename], password), 1):
            try:
                essay, question = key(raw, "essay_id"), key(raw, "prompt_name")
                if key(raw, split_field) != upstream:
                    raise ValueError("CSV split does not match its release file")
                assignment = text(raw["assignment"])
                if assignment is not None and assignment != "NA":
                    if prompts.setdefault(question, assignment) != assignment:
                        raise ValueError("conflicting assignment text for the same prompt name")
                context = text(raw["source_text"]) if persuade else pdf_assets.get(_prompt_slug(question))
                if not persuade and context is None:
                    raise ValueError("no source-text PDF matches the prompt name")
                if context is not None and materials.setdefault(question, context) != context:
                    raise ValueError("conflicting source material for the same prompt name")
                score = number(raw[score_field])
                if score is not None and not (1 <= score <= 6 and score.is_integer()):
                    raise ValueError("essay score must be a level from 1 to 6")
                answer = key(raw, "full_text")
                essay_key = essay, upstream
                if essay_key in essays:
                    _, _, prior = essays[essay_key]
                    # Discourse rows repeat the essay and sometimes differ in whitespace.
                    if not persuade or prior.source_question_key != question or prior.scores[score_field] != score:
                        raise ValueError("conflicting or duplicate essay record within a split")
                    if prior.answer != answer and (
                        prior.answer is None or prior.answer.split() != answer.split()
                    ):
                        raise ValueError("conflicting essay text within a split")
                    continue
                if (essay, "train") in essays:
                    if not persuade:
                        raise ValueError("essay ID appears in both train and test")
                    overlapping_ids.add(essay)
                metadata: dict[str, RuleParameter | None] = {"task": text(raw["task"])}
                if not persuade:
                    metadata["test_partition"] = text(raw["pubpriv"]) if upstream == "test" else None
                essays[essay_key] = (filename, ordinal, SourceRow(
                    (question,), None, None, answer, 6, {score_field: score},
                    split=split_for(upstream), answer_key=essay, source_question_key=question,
                    source_answer_key=essay, upstream_split=upstream, source_member=member,
                    score_maxima={score_field: 6}, metadata=metadata,
                ))
            except (KeyError, ValueError) as error:
                raise ValueError(f"{filename}: source record {ordinal}: {error}") from error

    for (essay, upstream), (filename, ordinal, row) in essays.items():
        question = row.source_question_key
        assert question is not None
        row = replace(row, prompt=prompts.get(question), source_material=materials.get(question))
        if essay in overlapping_ids:
            # This ID carries different texts across splits; keep both but benchmark neither.
            row = replace(row, split=None, answer_key=stable_id(essay, upstream),
                          metadata={**row.metadata, "source_id_in_both_splits": True})
        yield filename, ordinal, row


def _asap(paths: dict[str, Path]) -> Iterator[LocatedRow]:
    yield from _essay_records(paths, persuade=False)


def _persuade(paths: dict[str, Path]) -> Iterator[LocatedRow]:
    yield from _essay_records(paths, persuade=True)


def _mohler_v1(paths: dict[str, Path]) -> Iterator[LocatedRow]:
    name = "ShortAnswerGrading_v1.0.tar.gz"
    with tarfile.open(paths[name], "r:gz") as archive:
        for assignment in range(1, 4):
            member = f"ShortAnswerGrading_v1.0/assign{assignment}.txt"
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError(f"{name}: expected a text member at {member}")
            with stream:
                lines = stream.read().decode("utf-8").splitlines()
            question = answer_index = 0
            prompt = reference = None
            for ordinal, raw in enumerate(lines, 1):
                line = raw.strip()
                if not line:
                    continue
                if set(line) == {"#"}:
                    question += 1
                    answer_index = 0
                    prompt = reference = None
                elif line.startswith("Question:") and prompt is None and question:
                    prompt = text(line.removeprefix("Question:").lstrip())
                elif line.startswith("Answer:") and prompt is not None and reference is None:
                    reference = text(line.removeprefix("Answer:").lstrip())
                else:
                    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s+\[\d+\]\s*(.*)", line)
                    if match is None or prompt is None or reference is None or not 0 <= float(match[1]) <= 5:
                        raise ValueError(f"{member}: invalid question block or response at line {ordinal}")
                    answer_index += 1
                    question_key = f"{assignment}.{question}"
                    answer_key = f"{question_key}.{answer_index}"
                    yield name, ordinal, SourceRow(
                        (question_key,), prompt, reference, text(match[2]), 5, {"score_avg": float(match[1])},
                        answer_key=answer_key, source_question_key=question_key, source_answer_key=answer_key,
                        source_member=member, score_maxima={"score_avg": 5},
                    )


def _indexed_text(archive: ZipFile, member: str) -> dict[str, str]:
    records: dict[str, str] = {}
    for line in archive.read(member).decode("utf-8").splitlines():
        record_id, separator, body = line.partition(" ")
        if not separator or record_id in records:
            raise ValueError(f"{member}: missing or duplicate source key")
        records[record_id] = body
    return records


def _mohler_v2(paths: dict[str, Path]) -> Iterator[LocatedRow]:
    name = "ShortAnswerGrading_v2.0.zip"
    with ZipFile(paths[name]) as archive:
        prompts = _indexed_text(archive, "data/raw/questions")
        answers = _indexed_text(archive, "data/raw/answers")
        roster = archive.read("data/docs/files").decode("ascii").splitlines()
        for entry in filter(None, map(str.strip, roster)):
            question = entry.removeprefix("#").strip()
            member = f"data/raw/{question}"
            match = re.fullmatch(r"(\d+)\.(\d+)", question)
            if match is None:
                raise ValueError("invalid Mohler question ID in roster")
            exercise, item = map(int, match.groups())
            response_lines = archive.read(member).splitlines()
            rater_lines = [archive.read(f"data/scores/{question}/{key}").decode("ascii").splitlines()
                           for key in ("other", "me", "ave")]
            if any(len(lines) != len(response_lines) for lines in rater_lines):
                raise ValueError(f"{member}: mismatched number of responses and rater scores")
            for ordinal, (raw, other, me, average) in enumerate(
                zip(response_lines, *rater_lines, strict=True), 1,
            ):
                prefix = f"{question} ".encode("ascii")
                if not raw.startswith(prefix):
                    raise ValueError(f"{member}: unexpected question prefix at line {ordinal}")
                body = raw.removeprefix(prefix)
                metadata: dict[str, RuleParameter | None] = {"excluded_from_published_subset": entry.startswith("#")}
                try:
                    response = body.decode("utf-8")
                except UnicodeDecodeError:
                    # Three source lines contain non-UTF-8 bytes. Preserve them losslessly.
                    response = body.decode("latin-1")
                    metadata["source_encoding"] = "latin-1"
                answer_id = f"{question}.{ordinal - 1}"
                row = map_mohler({
                    "id": f"E{exercise:02}.Q{item:02}.A{ordinal - 1}",
                    "question": prompts[question], "instructor_answer": answers[question], "student_answer": response,
                    "score_grader_1": other, "score_grader_2": me, "score_avg": average,
                }, name)
                yield name, ordinal, replace(
                    row, source_question_key=question, source_answer_key=answer_id, source_member=member,
                    metadata=metadata,
                )


ARCHIVE_READERS: dict[SourceFormat, Callable[[dict[str, Path]], Iterator[LocatedRow]]] = {
    "asap_2": _asap,
    "persuade_2": _persuade,
    "mohler_v1": _mohler_v1,
    "mohler_v2": _mohler_v2,
}
