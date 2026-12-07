import json
import unittest
from copy import deepcopy
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from coadapt.contracts import (
    Answer,
    AssistantSuggested,
    CaseEvent,
    DatasetContent,
    GlobalTask,
    Grade,
    LearnerGradingInput,
    RuleSet,
    TeacherAction,
)

TESTS = Path(__file__).resolve().parent
DATA = TESTS.parent / "datasets" / "synthetic_proofs"
ACTION_ADAPTER = TypeAdapter(TeacherAction)


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        task = GlobalTask.model_validate_json((DATA / "exam.json").read_text(encoding="utf-8"))
        answers = [
            Answer.model_validate_json(line)
            for line in (DATA / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        cls.dataset = DatasetContent(task=task, answers=answers)
        cls.fixture = json.loads((TESTS / "fixtures" / "proofs_contracts.json").read_text(encoding="utf-8"))

    def test_existing_exam_and_answers_round_trip(self) -> None:
        payload = self.dataset.model_dump_json()
        self.assertEqual(DatasetContent.model_validate_json(payload), self.dataset)
        self.assertEqual(len(self.dataset.task.questions), 2)
        self.assertEqual(len(self.dataset.answers), 5)

    def test_duplicate_ids_are_rejected(self) -> None:
        original = self.dataset.model_dump(mode="json")
        for path, identifier in (
            (("task", "questions"), "question_id"),
            (("task", "official_rules"), "rule_id"),
            (("answers",), "answer_id"),
        ):
            with self.subTest(identifier=identifier):
                invalid = deepcopy(original)
                records = invalid
                for key in path:
                    records = records[key]
                records.append(records[0])
                with self.assertRaisesRegex(ValidationError, f"duplicate {identifier}"):
                    DatasetContent.model_validate(invalid)

    def test_rule_id_is_unique_across_scopes(self) -> None:
        exam = self.dataset.task.model_dump(mode="json")
        exam["questions"][0]["official_rules"][0]["rule_id"] = exam["official_rules"][0]["rule_id"]
        with self.assertRaisesRegex(ValidationError, "duplicate rule_id"):
            GlobalTask.model_validate(exam)

    def test_answer_question_must_exist(self) -> None:
        invalid = self.dataset.model_dump(mode="json")
        invalid["answers"][0]["question_id"] = "q99"
        with self.assertRaisesRegex(ValidationError, "unknown question_id: q99"):
            DatasetContent.model_validate(invalid)

    def test_answer_lineage_checks_references_and_split(self) -> None:
        bundle = self.dataset.model_dump(mode="json")
        answer, parent = bundle["answers"][:2]
        answer["parent_answer_id"] = parent["answer_id"]
        DatasetContent.model_validate(bundle)
        parent["split"] = "held_out"
        with self.assertRaisesRegex(ValidationError, "same question and split"):
            DatasetContent.model_validate(bundle)
        parent["split"] = "development"
        parent["parent_answer_id"] = answer["answer_id"]
        with self.assertRaisesRegex(ValidationError, "cycle in parent_answer_id"):
            DatasetContent.model_validate(bundle)
        answer["parent_answer_id"] = "missing"
        with self.assertRaisesRegex(ValidationError, "unknown parent_answer_id"):
            DatasetContent.model_validate(bundle)

    def test_scoped_rules_validate_task_and_question_references(self) -> None:
        for raw in self.fixture["private_rule_sets"]:
            rules = RuleSet.model_validate(raw)
            rules.validate_for_task(self.dataset.task)
            self.assertEqual(RuleSet.model_validate_json(rules.model_dump_json()), rules)
        raw = deepcopy(self.fixture["private_rule_sets"][1])
        raw["rules"][0]["question_id"] = "q99"
        with self.assertRaisesRegex(ValueError, "unknown question_id: q99"):
            RuleSet.model_validate(raw).validate_for_task(self.dataset.task)
        raw["task_id"] = "different-task"
        with self.assertRaisesRegex(ValueError, "different task_id"):
            RuleSet.model_validate(raw).validate_for_task(self.dataset.task)
        raw["teacher_id"] = None
        with self.assertRaisesRegex(ValidationError, "a teacher_id is required"):
            RuleSet.model_validate(raw)

    def test_question_maximum_must_be_positive_and_finite(self) -> None:
        for maximum in (0, -1, float("inf"), float("nan"), True):
            with self.subTest(maximum=maximum):
                invalid = self.dataset.task.model_dump(mode="json")
                invalid["questions"][0]["max_score"] = maximum
                with self.assertRaises(ValidationError):
                    GlobalTask.model_validate(invalid)

    def test_grade_bounds_and_citations_depend_on_the_question_and_rubric(self) -> None:
        event = CaseEvent.model_validate(self.fixture["case_events"][0])
        self.assertIsInstance(event.payload, AssistantSuggested)
        grade = event.payload.grade
        self.assertEqual(Grade.model_validate_json(grade.model_dump_json()), grade)
        question = self.dataset.task.questions[1]
        allowed_rule_ids = {"q2.proof_points"}
        grade.validate_for(question, allowed_rule_ids=allowed_rule_ids)
        Grade.model_validate(grade.model_dump() | {"total": 4}).validate_for(
            question, allowed_rule_ids=allowed_rule_ids
        )
        with self.assertRaisesRegex(ValueError, "exceeds max_score"):
            Grade.model_validate(grade.model_dump() | {"total": 4.5}).validate_for(
                question, allowed_rule_ids=allowed_rule_ids
            )
        with self.assertRaisesRegex(ValueError, "unavailable rule_ids"):
            grade.validate_for(question, allowed_rule_ids={"q1.proof_points"})
        for total in (-0.5, float("inf"), float("nan"), True):
            with self.subTest(total=total), self.assertRaises(ValidationError):
                Grade.model_validate(grade.model_dump() | {"total": total})

    def test_teacher_actions_validate_and_round_trip(self) -> None:
        request = {"request_id": "review-q2"}
        for action in (
            {"kind": "ask", "text": "Which step shows parity?"},
            {"kind": "clarify", "text": "An equivalent proof earns the bonus."},
            {"kind": "confirm"},
            {"kind": "accept"},
            {"kind": "override", "total": 3.5},
        ):
            with self.subTest(action=action):
                parsed = ACTION_ADAPTER.validate_python(request | action)
                self.assertEqual(ACTION_ADAPTER.validate_json(parsed.model_dump_json()), parsed)
        for action in (
            {"kind": "approve_rule"},
            {"kind": "ask"},
            {"kind": "override"},
            {"kind": "override", "total": -1},
            {"kind": "confirm", "total": 3},
        ):
            with self.subTest(action=action), self.assertRaises(ValidationError):
                ACTION_ADAPTER.validate_python(request | action)

    def test_case_events_round_trip(self) -> None:
        opening = self.fixture["case_events"][1]
        response = {
            "kind": "teacher_responded",
            "action": {"kind": "ask", "request_id": "review-q2", "text": "Which step shows parity?"},
        }
        unresolved = {"kind": "case_unresolved", "reason": "timeout"}
        for raw in (
            *self.fixture["case_events"],
            opening | {"payload": response},
            opening | {"payload": unresolved},
        ):
            event = CaseEvent.model_validate(raw)
            self.assertEqual(CaseEvent.model_validate_json(event.model_dump_json()), event)

    def test_case_events_reject_invalid_envelopes_and_payloads(self) -> None:
        original = self.fixture["case_events"][1]
        failures = (
            {"schema_version": 2},
            {"sequence": 0},
            {"occurred_at": "2026-12-03T08:00:01"},
            {"payload": {"kind": "unknown"}},
            {"payload": original["payload"] | {"actor": "assistant"}},
            {"payload": {"kind": "teacher_opened", "grade": {"total": 3.5, "rule_ids": ["private.rule"]}}},
        )
        for change in failures:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                CaseEvent.model_validate(original | change)

    def test_finalization_requires_a_grade_decision_and_preserves_the_override(self) -> None:
        original = self.fixture["case_events"][1]
        payload = {
            "kind": "grade_finalized",
            "decision": {"kind": "override", "request_id": "review-q2", "total": 3.5},
            "grade": {"total": 3.5},
        }
        recorded = CaseEvent.model_validate(original | {"payload": payload})
        self.assertEqual(CaseEvent.model_validate_json(recorded.model_dump_json()), recorded)
        clarification = {"kind": "clarify", "request_id": "review-q2", "text": "Consider equivalent proofs."}
        with self.assertRaises(ValidationError):
            CaseEvent.model_validate(original | {"payload": payload | {"decision": clarification}})
        with self.assertRaisesRegex(ValidationError, "does not match the teacher's override"):
            CaseEvent.model_validate(original | {"payload": payload | {"grade": {"total": 3}}})

    def test_learner_projection_uses_an_explicit_visible_schema(self) -> None:
        bundle = self.dataset.model_dump(mode="json")
        bundle["answers"][0]["source_ref"] = "source-opaque-id"
        dataset = DatasetContent.model_validate(bundle)
        view = dataset.learner_input("proofs-q1-complete")
        visible = view.model_dump(mode="json")
        self.assertEqual(view.answer_text, bundle["answers"][0]["text"])
        self.assertEqual(view.question.question_id, "q1")
        self.assertEqual(LearnerGradingInput.model_validate_json(view.model_dump_json()), view)
        self.assertNotIn("source-opaque-id", view.model_dump_json())
        for field in ("split", "source_ref", "learner_id", "teacher_private_rules", "reference_grade"):
            with self.subTest(field=field), self.assertRaisesRegex(ValidationError, "extra_forbidden"):
                LearnerGradingInput.model_validate(visible | {field: "restricted"})
        visible["question"]["private_rules"] = []
        with self.assertRaisesRegex(ValidationError, "extra_forbidden"):
            LearnerGradingInput.model_validate(visible)
