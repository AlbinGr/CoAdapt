import json
import unittest
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from data.access import DatasetView, read_source
from data.grading import GradeBook, read_grades
from data.models import DatasetContent, LearnerInput

SOURCE = Path(__file__).resolve().parents[1] / "datasets" / "synthetic_proofs" / "source.json"


def example_grade() -> dict:
    return {
        "grade_id": "g1",
        "case_id": "case-q2",
        "question_id": "q2",
        "answer_id": "proofs-q2-modulo",
        "stage": "assistant_opening",
        "total": 3,
        "rubric_version": "v1",
    }


class DataSchemaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.content = read_source(SOURCE)

    def grade_book(self, *grades: dict, version: str = "v1") -> GradeBook:
        return GradeBook.model_validate({
            "dataset": {"dataset_id": self.content.dataset.dataset_id, "version": version},
            "run_id": "demo",
            "teacher_id": "synthetic-teacher",
            "grades": grades,
        })

    def test_fixture_round_trip_and_lookup(self) -> None:
        encoded = self.content.model_dump_json()
        self.assertEqual(DatasetContent.model_validate_json(encoded), self.content)
        exam = json.loads(encoded)["exam"]
        self.assertEqual((exam["exam_id"], exam["name"]), ("proofs", "Synthetic proof exam"))

        view = DatasetView(self.content)
        self.assertEqual([row["development"] for row in view.question_rows()], [2, 3])
        self.assertEqual(view.answers_for_question("q2")[1].answer_id, "proofs-q2-modulo")
        self.assertIsNotNone(view.question("q2").reference_answer)
        with self.assertRaises(KeyError):
            view.answers_for_question("missing")

    def test_learner_view_keeps_official_context_but_rejects_grade_metadata(self) -> None:
        view = DatasetView(self.content)
        request = view.learner_input("proofs-q2-modulo")
        self.assertEqual(request.question.question_id, "q2")
        self.assertEqual(len(request.question.official_rules), 2)
        self.assertEqual(len(request.official_rules), 1)
        for field in ("grades", "teacher_private_rules", "split", "source_ref", "prompt_refs"):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                LearnerInput.model_validate({**request.model_dump(), field: "not allowed"})

    def test_bad_answer_links_are_rejected(self) -> None:
        for update, error in (
            ({"question_id": "missing"}, "unknown question_id"),
            ({"answer_id": "proofs-q1-incomplete"}, "duplicate answer_id"),
            ({"parent_answer_id": "proofs-q2-modulo"}, "same question and split"),
            ({"parent_answer_id": "proofs-q1-complete"}, "cycle"),
        ):
            with self.subTest(update=update), self.assertRaisesRegex(ValidationError, error):
                payload = self.content.model_dump(mode="json")
                payload["answers"][0].update(update)
                DatasetContent.model_validate(payload)

    def test_source_reports_bad_answer_line(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("source.json", "exam.json"):
                copyfile(SOURCE.parent / name, root / name)
            (root / "answers.jsonl").write_text("\nnot JSON\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"answers\.jsonl:2:"):
                read_source(root / "source.json")

    def test_read_grade_book_preserves_distinct_stages(self) -> None:
        opening = example_grade()
        final = {**opening, "grade_id": "g2", "stage": "teacher_final", "total": 3.5, "decision_ref": "event-4"}
        book = self.grade_book(opening, final)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "grades.json"
            path.write_text(book.model_dump_json(), encoding="utf-8")
            loaded = read_grades(path, self.content)
        self.assertEqual([grade.total for grade in loaded.grades_for_question("q2")], [3.0, 3.5])
        self.assertEqual(loaded.grades_for_question("q1"), ())

    def test_invalid_grade_links_and_scores_are_rejected(self) -> None:
        for update, error in (
            ({"answer_id": "missing"}, "unknown answer_id"),
            ({"question_id": "q1"}, "question_id does not match answer"),
            ({"total": 4.5}, "total exceeds max_score"),
            ({"total": float("nan")}, "finite number"),
            ({"stage": "teacher_final"}, "decision_ref is required"),
        ):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, error):
                self.grade_book({**example_grade(), **update}).validate_for(self.content)
        with self.assertRaisesRegex(ValueError, "same dataset ID and version"):
            self.grade_book(example_grade(), version="v2").validate_for(self.content)
        with self.assertRaisesRegex(ValueError, "duplicate assistant_opening"):
            self.grade_book(example_grade(), {**example_grade(), "grade_id": "g2"})

    def test_question_criterion_overrides_shared_bound(self) -> None:
        payload = self.content.model_dump(mode="json")
        criterion = {"criterion_id": "reasoning", "text": "Justify the proof", "max_score": 3}
        payload["exam"]["criteria"] = [criterion]
        payload["exam"]["questions"][1]["criteria"] = [{**criterion, "max_score": 2}]
        content = DatasetContent.model_validate(payload)
        grade = {**example_grade(), "criterion_scores": [{"criterion_id": "reasoning", "points": 2}]}
        self.grade_book(grade).validate_for(content)
        grade["criterion_scores"] = [{"criterion_id": "reasoning", "points": 2.5}]
        with self.assertRaisesRegex(ValueError, "reasoning exceeds max_score"):
            self.grade_book(grade).validate_for(content)
