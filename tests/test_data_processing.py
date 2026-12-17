import hashlib
import json
import tarfile
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import ValidationError

from data.models import DatasetContent
from data.processing import process_available, process_dataset
from data.processing.records import read_draft, read_references

SCIARG_ROW = {
    "question_id": "item-a", "response_id": "response-a", "topic": "sound", "language": "eu",
    "question": "prompt", "student_answer": "response", "rubric_id": "scale-a", "label": "complete",
    "rubric": [
        {"label": "incomplete", "description": "Missing evidence", "ordinal_rank": 0},
        {"label": "complete", "description": "Uses evidence", "ordinal_rank": 1},
    ],
    "rubric_guidance": {"complete": ["Consider the evidence", "Check the conclusion"]},
    "requires_image": True, "image_path": "figures/example.png",
    "assessment_phase": "pre", "instructor_comment": "comment for evaluator",
}


class DataProcessingTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.raw = self.root / "raw"
        self.output = self.root / "processed"

    def release(self, name: str, *, archive: bool = False) -> Path:
        storage = self.raw.with_name("archives") if archive else self.raw
        directory = storage / name / "v1"
        directory.mkdir(parents=True)
        return directory

    def manifest(
        self, name: str, release: Path, *, assets: tuple[str, ...] = (), archive: bool = False,
    ) -> Path:
        path = self.root / name / "source.json"
        path.parent.mkdir()
        files = {p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in release.iterdir()}
        for asset in assets:
            files[asset]["role"] = "asset"
        path.write_text(json.dumps({
            "schema_version": 1, "source_kind": "archive" if archive else "external", "format": name,
            "dataset_id": name, "source_revision": "v1", "title": name, "files": files,
        }), encoding="utf-8")
        return path

    def test_batch_exports_draft_and_linked_labels_without_joining_grade_matrix(self) -> None:
        raw = self.release("digiklausur")
        (raw / "asag_dataset.csv").write_text(
            "question_id,question,ref_answer,student_answer,grades_round\n"
            "01,question,reference,,0\n"
            "01,question,reference,response,2\n",
            encoding="utf-8",
        )
        (raw / "grades.csv").write_text("Question,learner\n01,2\n", encoding="utf-8")
        self.manifest("digiklausur", raw)
        result, = process_available(self.root, self.raw, self.output)
        draft = read_draft(result.directory)
        self.assertEqual((draft.exam.exam_id, result.questions, result.answers), ("digiklausur", 1, 2))
        self.assertIsNone(draft.answers[0].text)
        self.assertIsNone(draft.answers[0].split)
        self.assertNotIn("grades_round", draft.model_dump_json())
        references = read_references(result.directory, draft)
        label = references.by_answer_id[draft.answers[0].answer_id]
        self.assertEqual(label.scores, {"grades_round": 0})
        self.assertEqual(label.source_question_key, "01")
        self.assertEqual(label.question_id, draft.answers[0].question_id)
        with self.assertRaises(ValidationError):
            DatasetContent.model_validate_json((result.directory / "dataset.json").read_bytes())

        self.assertEqual(list(process_available(self.root, self.raw, self.output)), [result])
        saved = result.directory / "dataset.json"
        saved.write_text("local edit", encoding="utf-8")
        with self.assertRaisesRegex(FileExistsError, "refusing to replace changed draft"):
            list(process_available(self.root, self.raw, self.output))
        self.assertEqual(saved.read_text(encoding="utf-8"), "local edit")

    def test_refuses_raw_checksum_mismatch_before_saving(self) -> None:
        raw = self.release("digiklausur")
        path = raw / "asag_dataset.csv"
        path.write_text("original", encoding="utf-8")
        manifest = self.manifest("digiklausur", raw)
        path.write_text("different", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            process_dataset(manifest, self.raw, self.output)
        self.assertFalse(self.output.exists())

    def test_asag_groups_by_corpus_and_reference_not_reused_indexes(self) -> None:
        raw = self.release("asag2024")
        row = {
            "question": "prompt", "reference_answer": "solution", "provided_answer": "response",
            "grade": 2, "normalized_grade": 1, "weight": 1, "data_source": "corpus", "index": 7,
        }
        pq.write_table(pa.Table.from_pylist([row, {**row, "question": None}]), raw / "train.parquet")
        pq.write_table(pa.Table.from_pylist([row, {**row, "reference_answer": "other"}]), raw / "test.parquet")
        result = process_dataset(self.manifest("asag2024", raw), self.raw, self.output)
        draft = read_draft(result.directory)
        self.assertEqual((result.questions, result.answers), (3, 4))
        self.assertEqual(len({answer.answer_id for answer in draft.answers}), 4)
        self.assertEqual(sum(q.prompt is None for q in draft.exam.questions), 1)
        self.assertTrue(all(q.max_score is None for q in draft.exam.questions))
        self.assertEqual(draft.answers[0].question_id, draft.answers[2].question_id)
        self.assertEqual([answer.split for answer in draft.answers],
                         ["held_out", "held_out", "development", "development"])
        labels = read_references(result.directory, draft).by_answer_id
        self.assertEqual({label.source_answer_key for label in labels.values()}, {"7"})
        self.assertEqual({label.upstream_split for label in labels.values()}, {"train", "test"})

    def test_authorized_engsaf_format_preserves_the_ordinal_label_without_inventing_marks(self) -> None:
        raw = self.release("engsaf")
        for split in ("train", "validation", "test"):
            (raw / f"{split}.csv").write_text(
                "question,reference_answer,student_answer,score,mark_scheme,rationale\n"
                "prompt,solution,response,1,scheme,generated feedback\n",
                encoding="utf-8",
            )
        result = process_dataset(self.manifest("engsaf", raw), self.raw, self.output)
        draft = read_draft(result.directory)
        self.assertEqual((result.questions, result.answers), (1, 3))
        self.assertIsNone(draft.exam.questions[0].max_score)
        self.assertEqual(draft.exam.questions[0].official_rules, ())
        labels = read_references(result.directory, draft)
        label = labels.by_answer_id[draft.answers[0].answer_id]
        self.assertEqual(label.score_maxima, {"score": 2})
        self.assertEqual(label.metadata["synthetic_rationale"], "generated feedback")

    def test_sciarg_keeps_shared_rubric_and_figure_in_draft_but_labels_restricted(self) -> None:
        raw = self.release("sciarg_eu")
        rows = (
            SCIARG_ROW,
            {**SCIARG_ROW, "response_id": "response-b", "label": "incomplete"},
            {**SCIARG_ROW, "question_id": "item-b", "response_id": "response-c",
             "question": "second prompt", "requires_image": False, "image_path": None},
        )
        (raw / "responses.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        (raw / "example.png").write_bytes(b"opaque figure asset")
        result = process_dataset(self.manifest("sciarg_eu", raw, assets=("example.png",)), self.raw, self.output)
        draft = read_draft(result.directory)
        first, second = draft.exam.questions
        self.assertEqual((result.questions, result.answers), (2, 3))
        self.assertEqual([answer.question_id for answer in draft.answers],
                         [first.question_id, first.question_id, second.question_id])
        self.assertEqual(first.image_file, "example.png")
        self.assertIsNone(second.image_file)
        self.assertIsNone(first.max_score)
        self.assertIsNone(first.reference_answer)
        self.assertTrue(all(answer.split is None for answer in draft.answers))
        rule = first.official_rules[1]
        self.assertEqual(rule.text, "Uses evidence")
        self.assertEqual(rule.parameters, {
            "label": "complete", "ordinal_rank": 1,
            "coding_guidance": "Consider the evidence\nCheck the conclusion",
        })
        self.assertNotEqual(rule.rule_id, second.official_rules[1].rule_id)
        self.assertNotIn("instructor_label", draft.model_dump_json())
        self.assertNotIn("comment for evaluator", draft.model_dump_json())

        labels = read_references(result.directory, draft).by_answer_id
        by_response = {label.source_answer_key: label for label in labels.values()}
        self.assertEqual(by_response["response-b"].scores, {"instructor_ordinal_rank": 0})
        self.assertEqual(by_response["response-a"].score_maxima, {"instructor_ordinal_rank": 1})
        self.assertEqual(by_response["response-a"].metadata["instructor_label"], "complete")
        self.assertEqual(by_response["response-a"].metadata["instructor_comment"], "comment for evaluator")
        self.assertEqual(by_response["response-a"].metadata["assessment_phase"], "pre")

    def test_sciarg_refuses_to_publish_if_required_image_is_not_declared(self) -> None:
        raw = self.release("sciarg_eu")
        (raw / "responses.jsonl").write_text(json.dumps(SCIARG_ROW), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "required image 'example.png' is not a declared raw asset"):
            process_dataset(self.manifest("sciarg_eu", raw), self.raw, self.output)
        self.assertFalse(self.output.exists())

    def test_asap_links_pdf_and_recovers_missing_assignment_using_the_prompt_key(self) -> None:
        raw = self.release("asap_2", archive=True)
        header = "essay_id,prompt_name,assignment,full_text,set,pubpriv,score,task,gender\n"
        for split, row in (
            ("train", "01,Car-free cities,NA,an essay,train,0,5,source-based,private value\n"),
            ("test", "02,Car-free cities,Write about the reading,a second essay,test,private,6,source-based,\n"),
        ):
            stem = f"ASAP_2_Final_github_{split}"
            with ZipFile(raw / f"{stem}.zip", "w") as archive:
                archive.writestr(f"{stem}.csv", header + row)
        with ZipFile(raw / "ASAP_2_source_texts.zip", "w") as archive:
            archive.writestr("ASAP2_source-texts/FL2_car-free_cities.pdf", b"test reading")
        self.manifest("asap_2", raw, archive=True, assets=("ASAP_2_source_texts.zip",))

        result, = process_available(self.root, self.raw, self.output, ["asap_2"])
        draft = read_draft(result.directory)
        question, = draft.exam.questions
        self.assertEqual(question.prompt, "Write about the reading")
        self.assertEqual(question.source_material, "ASAP_2_source_texts.zip:ASAP2_source-texts/FL2_car-free_cities.pdf")
        self.assertEqual([answer.split for answer in draft.answers], ["development", "held_out"])
        references = read_references(result.directory, draft).by_answer_id
        self.assertEqual(references[draft.answers[1].answer_id].metadata["test_partition"], "private")
        self.assertEqual(references[draft.answers[1].answer_id].source_member, "ASAP_2_Final_github_test.csv")
        self.assertNotIn("private value", (result.directory / "restricted/references.json").read_text(encoding="utf-8"))

    def test_persuade_groups_discourse_rows_and_keeps_cross_split_variants_unassigned(self) -> None:
        raw = self.release("persuade_2", archive=True)
        header = ("essay_id,prompt_name,assignment,source_text,task,full_text,holistic_essay_score,"
                  "competition_set,discourse_id\n")
        base = "prompt,Write an argument,Reading title,source-based"
        (raw / "persuade_corpus_2.0_train.csv").write_text(header + (
            f"1,{base},An essay,4,train,annotation-a\n"
            f"1,{base},An  essay,4,train,annotation-b\n"
            f"2,{base},Other response,6,train,annotation-c\n"
        ), encoding="utf-8")
        with ZipFile(raw / "persuade_corpus_2.0_test.zip", "w") as archive:
            archive.writestr("persuade_corpus_2.0_test.csv", header + f"1,{base},Another version,5,test,annotation-d\n")
        result = process_dataset(self.manifest("persuade_2", raw, archive=True), self.raw, self.output)
        draft = read_draft(result.directory)
        first, second, third = draft.answers
        self.assertEqual([a.text for a in draft.answers], ["An essay", "Other response", "Another version"])
        self.assertEqual([a.split for a in draft.answers], [None, "development", None])
        labels = read_references(result.directory, draft).by_answer_id
        self.assertEqual(labels[first.answer_id].source_answer_key, labels[third.answer_id].source_answer_key)
        self.assertEqual(labels[third.answer_id].scores, {"holistic_essay_score": 5})
        self.assertNotIn("source_id_in_both_splits", labels[second.answer_id].metadata)
        self.assertTrue(labels[first.answer_id].metadata["source_id_in_both_splits"])

    def test_mohler_v1_reads_separate_blocks_without_storing_learner_codes(self) -> None:
        raw = self.release("mohler_v1", archive=True)
        with tarfile.open(raw / "ShortAnswerGrading_v1.0.tar.gz", "w:gz") as archive:
            for assignment in (1, 2, 3):
                body = b"###\n Question: Prompt\n Answer: Solution\n\n4.5 [99999] Response\n"
                member = tarfile.TarInfo(f"ShortAnswerGrading_v1.0/assign{assignment}.txt")
                member.size = len(body)
                archive.addfile(member, BytesIO(body))
        result = process_dataset(self.manifest("mohler_v1", raw, archive=True), self.raw, self.output)
        draft = read_draft(result.directory)
        self.assertEqual((result.questions, result.answers), (3, 3))
        labels = read_references(result.directory, draft).by_answer_id
        first = labels[draft.answers[0].answer_id]
        self.assertEqual((first.source_row, first.scores), (5, {"score_avg": 4.5}))
        self.assertNotIn("99999", first.model_dump_json())

    def test_mohler_v2_marks_excluded_questions_and_joins_the_native_rater_scales(self) -> None:
        raw = self.release("mohler_v2", archive=True)
        with ZipFile(raw / "ShortAnswerGrading_v2.0.zip", "w") as archive:
            archive.writestr("data/docs/files", "#11.1\n")
            archive.writestr("data/raw/questions", "11.1 Prompt\n")
            archive.writestr("data/raw/answers", "11.1 Solution\n")
            archive.writestr("data/raw/11.1", b"11.1 Response one\n11.1 Response two\n")
            archive.writestr("data/scores/11.1/other", "6\n9\n")
            archive.writestr("data/scores/11.1/me", "8\n7\n")
            archive.writestr("data/scores/11.1/ave", "3.5\n4\n")
        result = process_dataset(self.manifest("mohler_v2", raw, archive=True), self.raw, self.output)
        draft = read_draft(result.directory)
        last = read_references(result.directory, draft).by_answer_id[draft.answers[1].answer_id]
        self.assertEqual(last.source_member, "data/raw/11.1")
        self.assertEqual(last.scores, {"score_grader_1": 9, "score_grader_2": 7, "score_avg": 4})
        self.assertEqual(last.score_maxima, {"score_grader_1": 10, "score_grader_2": 10, "score_avg": 5})
        self.assertTrue(last.metadata["excluded_from_published_subset"])
