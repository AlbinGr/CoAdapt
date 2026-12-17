"""Load a YAML grading configuration and render its selected prompt data."""

import json
from collections.abc import Iterable
from pathlib import Path
from string import Formatter
from typing import Literal

from .access import DatasetView, read_source
from .config import read_yaml_settings
from .models import (
    DatasetRef, Identifier, LearnerInput, PromptRef, Question, Record, RubricScope, Rule, Score, Text,
    require_unique,
)
from .processing.records import DatasetDraft
from .prompts import GradeProposal, GradingContext

GRADE_OUTPUT_MODELS = {"v2": GradeProposal}


class PromptTemplate(PromptRef):
    role: Literal["system", "user"]
    text: Text

    def render(self, **values: str) -> dict[str, str]:
        fields = {
            (field, spec, conversion)
            for _, field, spec, conversion in Formatter().parse(self.text)
            if field is not None
        }
        if fields != {(name, "", None) for name in values}:
            raise ValueError(f"{self.prompt_id}@{self.version}: incompatible template placeholders")
        return {"role": self.role, "content": self.text.format(**values)}


class PromptCatalog(Record):
    templates: tuple[PromptTemplate, ...]

    def select(self, reference: PromptRef, role: Literal["system", "user"]) -> PromptTemplate:
        matches = [
            item for item in self.templates
            if (item.prompt_id, item.version) == (reference.prompt_id, reference.version)
        ]
        if len(matches) != 1 or matches[0].role != role:
            raise ValueError(f"expected one {role} template for {reference.prompt_id}@{reference.version}")
        return matches[0]


class ScopedRule(Record):
    question_id: Identifier | None
    rule: Rule


class ExampleSource(Record):
    example_id: Identifier
    answer_id: Identifier
    total: Score
    rationale: Text | None


class PromptSupplements(Record):
    dataset: DatasetRef
    rules: tuple[ScopedRule, ...]
    examples: tuple[ExampleSource, ...]


class GradingConfig(Record):
    source: Path
    source_format: Literal["exam_jsonl_v1", "processed_draft"] = "exam_jsonl_v1"
    dataset: DatasetRef
    reference_grades: Path | None = None
    answer_id: Identifier | None = None
    prompt_catalog: Path
    system_prompt: PromptRef
    task_prompt: PromptRef
    output_schema: Literal["v2"]
    rubric: Path | None = None
    require_reference_solution: bool = False
    supplements: Path | None = None
    inferred_rule_ids: tuple[Identifier, ...] = ()
    example_ids: tuple[Identifier, ...] = ()


def load_grading_config(path: Path, overrides: Iterable[str] = ()) -> GradingConfig:
    return GradingConfig.model_validate(read_yaml_settings(path, overrides))


def _draft_learner(draft: DatasetDraft, answer_id: str) -> LearnerInput:
    answer = next((item for item in draft.answers if item.answer_id == answer_id), None)
    if answer is None:
        raise KeyError(f"unknown answer_id: {answer_id}")
    question = next(item for item in draft.exam.questions if item.question_id == answer.question_id)
    if question.image_file is not None or question.source_material is not None:
        raise ValueError(f"question {question.question_id} requires additional materials")
    return LearnerInput(
        exam_id=draft.exam.exam_id,
        instructions=draft.exam.instructions,
        official_rules=draft.exam.official_rules,
        effective_criteria=tuple({
            item.criterion_id: item for item in (*draft.exam.criteria, *question.criteria)
        }.values()),
        question=Question.model_validate(question.model_dump()),
        answer_id=answer.answer_id,
        answer_text=answer.text,
    )


def load_grading_request(
    path: Path, overrides: Iterable[str] = (),
) -> tuple[GradingConfig, GradingContext, list[dict[str, str]]]:
    """Resolve paths relative to the YAML file and render the configured request."""
    config = load_grading_config(path, overrides)
    answer_id = config.answer_id
    if answer_id is None:
        raise ValueError("answer_id is required to render one grading request; select it with --set answer_id=ID")
    base = path.parent
    source = base / config.source
    if config.source_format == "processed_draft":
        draft = DatasetDraft.model_validate_json(source.read_bytes())
        dataset_ref = draft.dataset
        learner = _draft_learner(draft, answer_id)
        find_answer = {answer.answer_id: answer for answer in draft.answers}.__getitem__
    else:
        dataset = read_source(source)
        dataset_ref = dataset.dataset
        view = DatasetView(dataset)
        learner = view.learner_input(answer_id)
        find_answer = view.answer
    if dataset_ref != config.dataset:
        raise ValueError("exam source does not match the configured dataset version")
    question = learner.question
    if config.require_reference_solution and question.reference_answer is None:
        raise ValueError(f"question {question.question_id} has no reference solution")
    rubric = RubricScope()
    if config.rubric is not None:
        rubric = RubricScope.model_validate_json((base / config.rubric).read_bytes())

    supplements = PromptSupplements(dataset=config.dataset, rules=(), examples=())
    if config.supplements is not None:
        supplements = PromptSupplements.model_validate_json((base / config.supplements).read_bytes())
        if supplements.dataset != config.dataset:
            raise ValueError("prompt supplements do not match the configured dataset version")

    require_unique((item.rule.rule_id for item in supplements.rules), "supplemental rule_id")
    require_unique((item.example_id for item in supplements.examples), "supplemental example_id")
    rules = {item.rule.rule_id: item for item in supplements.rules}
    global_rules = []
    exercise_rules = []
    for rule_id in config.inferred_rule_ids:
        item = rules.get(rule_id)
        if item is None:
            raise ValueError(f"unknown supplemental rule: {rule_id}")
        if item.question_id is None:
            global_rules.append(item.rule)
        elif item.question_id == question.question_id:
            exercise_rules.append(item.rule)
        else:
            raise ValueError(f"rule {rule_id} does not apply to question {question.question_id}")

    examples = []
    example_sources = {item.example_id: item for item in supplements.examples}
    for example_id in config.example_ids:
        item = example_sources.get(example_id)
        if item is None:
            raise ValueError(f"unknown supplemental example: {example_id}")
        answer = find_answer(item.answer_id)
        if (
            answer.answer_id == learner.answer_id
            or answer.question_id != question.question_id
            or answer.split != "development"
        ):
            raise ValueError(f"example {example_id} is ineligible for answer {learner.answer_id}")
        examples.append({
            "example_id": example_id, "answer_text": answer.text, "total": item.total, "rationale": item.rationale,
        })

    context = GradingContext.model_validate({
        "global": {
            "official_instructions": "\n\n".join(filter(None, (learner.instructions, rubric.instructions))) or None,
            "official_rules": (*learner.official_rules, *rubric.official_rules),
            "inferred_rules": global_rules,
        },
        "exercise": {
            "question": question.prompt,
            "max_score": question.max_score,
            "reference_solution": question.reference_answer,
            "official_instructions": question.instructions,
            "official_rules": question.official_rules,
            "inferred_rules": exercise_rules,
            "criteria": tuple({
                criterion.criterion_id: criterion for criterion in (*rubric.criteria, *learner.effective_criteria)
            }.values()),
        },
        "retrieved_examples": examples,
        "answer_text": learner.answer_text,
    })

    catalog = PromptCatalog.model_validate_json((base / config.prompt_catalog).read_bytes())
    payload = context.model_dump(mode="json", exclude_defaults=True)
    global_context = payload.pop("global")
    output_model = GRADE_OUTPUT_MODELS[config.output_schema]
    messages = [
        catalog.select(config.system_prompt, "system").render(
            global_context_json=json.dumps(global_context, indent=2, ensure_ascii=False, allow_nan=False),
            output_schema_json=json.dumps(output_model.model_json_schema(), indent=2),
        ),
        catalog.select(config.task_prompt, "user").render(
            exercise_context_json=json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False),
        ),
    ]
    return config, context, messages
