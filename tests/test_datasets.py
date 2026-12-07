import csv
import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from coadapt.dataset_sources import sha256
from coadapt.datasets import approve_draft, check_draft, import_source, load_snapshot


FIXTURE = Path(__file__).resolve().parents[1] / "datasets" / "synthetic_proofs"


class DatasetTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.home = self.root / "data"

    def test_synthetic_nulls_then_review_approval_and_tamper_check(self):
        source = self.root / "source"
        shutil.copytree(FIXTURE, source)
        exam_path = source / "exam.json"
        exam = json.loads(exam_path.read_bytes())
        rules = exam["questions"][1].pop("official_rules")
        exam_path.write_text(json.dumps(exam), encoding="utf-8")
        draft = import_source(source / "source.json", self.home)
        self.assertIn({"item_id": "q2", "field": "official_rules", "reason": "missing"}, check_draft(draft))
        with self.assertRaisesRegex(ValueError, "requires review"):
            approve_draft(draft, self.home, "v1", "fixture reviewer")
        edited = draft / "exam.json"
        record = json.loads(edited.read_bytes())
        self.assertIsNone(record["questions"][1]["official_rules"])
        record["questions"][1]["official_rules"] = rules
        edited.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(import_source(source / "source.json", self.home), draft)
        self.assertEqual(check_draft(draft), [])
        approved = approve_draft(draft, self.home, "v1", "fixture reviewer")
        self.assertEqual(len(load_snapshot(approved).answers), 5)
        split = [a.answer_id for a in load_snapshot(approved).answers if a.split == "development"]
        self.assertEqual(load_snapshot(approved).learner_input(split[0]).question.question_id, "q1")
        with self.assertRaisesRegex(ValueError, "already exists"):
            approve_draft(draft, self.home, "v1", "fixture reviewer")
        (approved / "exam.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "checksum"):
            load_snapshot(approved)

    def test_dangling_question_is_flagged(self):
        draft = import_source(FIXTURE / "source.json", self.home)
        path = draft / "answers.jsonl"
        records = path.read_text(encoding="utf-8").splitlines()
        answer = json.loads(records[0]) | {"question_id": "unknown"}
        records[0] = json.dumps(answer)
        path.write_text("\n".join(records) + "\n", encoding="utf-8")
        self.assertIn("unknown_question", [issue["reason"] for issue in check_draft(draft)])
        with self.assertRaisesRegex(ValueError, "unknown_question"):
            approve_draft(draft, self.home, "v1", "fixture reviewer")

    def test_external_draft_preserves_unanswered_rows_and_restricts_labels(self):
        path = self.root / "train.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("question", "student_answer", "reference_answer", "mark_scheme", "score", "rationale"))
            writer.writerow(("Question?", "", "", "0 to 2", "0", "Hidden feedback"))
        source = self.root / "source.json"
        source.write_text(json.dumps({
            "schema_version": 1, "dataset_id": "example", "source_revision": "v1", "title": "Example",
            "format": "engsaf", "source_kind": "external", "files": {"train.csv": {"sha256": sha256(path)}},
        }), encoding="utf-8")
        draft = import_source(source, self.home, self.root)
        answer = json.loads((draft / "answers.jsonl").read_bytes())
        self.assertIsNone(answer["text"])
        self.assertNotIn("score", answer)
        question = json.loads((draft / "exam.json").read_bytes())["questions"][0]
        self.assertIsNone(question["reference_answer"])
        self.assertIsNone(question["official_rules"])
        restricted = self.home / "restricted/evaluation/example/drafts/v1/references.jsonl"
        self.assertEqual(json.loads(restricted.read_bytes())["synthetic_rationale"], "Hidden feedback")
        with self.assertRaisesRegex(ValueError, "data-use decision"):
            approve_draft(draft, self.home, "v1", "fixture reviewer")
        with self.assertRaisesRegex(ValueError, "requires review"):
            approve_draft(draft, self.home, "v1", "fixture reviewer", "Test-only authorization")
