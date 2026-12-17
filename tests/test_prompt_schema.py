import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from pydantic import ValidationError

from data.prompt_config import load_grading_config, load_grading_request
from data.prompts import GradeProposal, GradingContext

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "instructions" / "prompts" / "schemas"


class GradingConfigTests(unittest.TestCase):
    def test_base_config_targets_the_exam_without_selecting_an_answer(self) -> None:
        path = ROOT / "src/data/configs/base_config.yaml"
        self.assertIsNone(load_grading_config(path).answer_id)
        with self.assertRaisesRegex(ValueError, "answer_id is required"):
            load_grading_request(path)

    def test_request_does_not_read_restricted_reference_grades(self) -> None:
        path = ROOT / "src/data/configs/official_only.yaml"
        with TemporaryDirectory() as directory:
            missing = Path(directory) / "references.json"
            config, context, _ = load_grading_request(path, (
                f"reference_grades={json.dumps(str(missing))}",
                "answer_id=proofs-q2-reference",
            ))
        self.assertEqual(config.reference_grades, missing)
        self.assertIsNotNone(context.exercise.reference_solution)

    def test_overrides_replace_nested_and_list_settings(self) -> None:
        config, context, _ = load_grading_request(
            ROOT / "src/data/configs/with_precedent.yaml",
            ("system_prompt={prompt_id: grade_global, version: v1}", "system_prompt.version=v2",
             "inferred_rule_ids=[]", "example_ids=[]", "require_reference_solution=true"),
        )
        self.assertEqual(config.system_prompt.version, "v2")
        self.assertEqual(context.global_context.inferred_rules, ())
        self.assertEqual(context.exercise.inferred_rules, ())
        self.assertEqual(context.retrieved_examples, ())
        self.assertIsNotNone(context.exercise.reference_solution)

    def test_configs_select_different_contexts(self) -> None:
        for name, rule_count, example_count in (("official_only", 0, 0), ("with_precedent", 2, 1)):
            with self.subTest(config=name):
                _, context, messages = load_grading_request(ROOT / "src/data/configs" / f"{name}.yaml")
                self.assertEqual(len(context.global_context.inferred_rules) + len(context.exercise.inferred_rules),
                                 rule_count)
                self.assertEqual(len(context.retrieved_examples), example_count)
                self.assertEqual([message["role"] for message in messages], ["system", "user"])
                self.assertIn(context.answer_text, messages[1]["content"])

    def test_rejects_inferred_rule_for_a_different_question(self) -> None:
        path = ROOT / "src/data/configs/with_precedent.yaml"
        config = yaml.safe_load(path.read_text())
        for key in ("source", "prompt_catalog", "supplements"):
            config[key] = str((path.parent / config[key]).resolve())
        config["answer_id"] = "proofs-q2-reference"
        with TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.yaml"
            invalid.write_text(yaml.safe_dump(config))
            with self.assertRaisesRegex(ValueError, "does not apply to question q2"):
                load_grading_request(invalid)


class PromptSchemaTests(unittest.TestCase):
    def setUp(self) -> None:
        rule = {"rule_id": "justification", "target_key": "reasoning", "text": "Credit the stated reasoning."}
        self.payload = {
            "global": {"official_instructions": None, "official_rules": [rule], "inferred_rules": []},
            "exercise": {
                "question": "Explain the result.",
                "max_score": 2,
                "reference_solution": None,
                "official_instructions": None,
                "official_rules": [],
                "inferred_rules": [],
                "criteria": [],
            },
            "retrieved_examples": [
                {"example_id": "example-1", "answer_text": "A partial explanation.", "total": 1, "rationale": None}
            ],
            "answer_text": "An explanation of the result.",
        }
        self.proposal = {
            "total": 2,
            "rationale": "The answer justifies the result.",
            "rule_ids": ["justification"],
            "example_ids": ["example-1"],
        }

    def test_json_exports_match_pydantic_models(self) -> None:
        for filename, model in (
            ("grading_context/v1.json", GradingContext),
            ("grade_output/v2.json", GradeProposal),
        ):
            with self.subTest(filename=filename):
                self.assertEqual(json.loads((SCHEMAS / filename).read_text()), model.model_json_schema())

    def test_context_uses_wire_alias_and_checks_references(self) -> None:
        context = GradingContext.model_validate(self.payload)
        self.assertIn("global", context.model_dump(mode="json"))
        self.assertEqual(GradingContext.model_validate_json(context.model_dump_json()), context)

        example = self.payload["retrieved_examples"][0]
        for examples, error in (
            ([{**example, "total": 3}], "exceeds max_score"),
            ([example, example], "duplicate example_id"),
        ):
            with self.subTest(examples=examples), self.assertRaisesRegex(ValidationError, error):
                GradingContext.model_validate({**self.payload, "retrieved_examples": examples})
        self.payload["exercise"]["inferred_rules"] = self.payload["global"]["official_rules"]
        with self.assertRaisesRegex(ValidationError, "duplicate rule_id"):
            GradingContext.model_validate(self.payload)

    def test_proposal_checks_shape_and_context(self) -> None:
        context = GradingContext.model_validate(self.payload)
        GradeProposal.model_validate_json(json.dumps(self.proposal)).validate_for(context)
        for update in ({"total": "2"}, {"total": float("inf")}, {"rule_ids": ["justification"] * 2}):
            with self.subTest(update=update), self.assertRaises(ValidationError):
                GradeProposal.model_validate({**self.proposal, **update})
        for update, error in (
            ({"total": 3}, "exceeds max_score"),
            ({"rule_ids": ["unknown"]}, "unknown rule_ids"),
            ({"example_ids": ["unknown"]}, "unknown example_ids"),
        ):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, error):
                GradeProposal.model_validate({**self.proposal, **update}).validate_for(context)
