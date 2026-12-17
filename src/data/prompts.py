"""Pydantic contracts for a rendered grading context and grade proposal."""

from typing import Self

from pydantic import ConfigDict, Field, model_validator

from .models import Criterion, Identifier, PositiveNumber, Record, Rule, Score, Text, require_unique

JSON_SCHEMA_DRAFT = "https://json-schema.org/draft/2020-12/schema"


class GradingRubric(Record):
    """Official instructions and resolved rules for one scope."""

    official_instructions: Text | None
    official_rules: tuple[Rule, ...]
    inferred_rules: tuple[Rule, ...]


class ExerciseGradingContext(GradingRubric):
    """Exercise prompt, score scale, and effective grading materials."""

    question: Text
    max_score: PositiveNumber
    reference_solution: Text | None
    criteria: tuple[Criterion, ...]


class RetrievedExample(Record):
    """Authorized projection of a previously graded submission."""

    example_id: Identifier
    answer_text: Text
    total: Score
    rationale: Text | None


class GradingContext(Record):
    """Authorized context projected into the messages for one grading call."""

    model_config = ConfigDict(
        title="Resolved grading context v1",
        serialize_by_alias=True,
        json_schema_extra={"$schema": JSON_SCHEMA_DRAFT},
    )

    global_context: GradingRubric = Field(alias="global")
    exercise: ExerciseGradingContext
    retrieved_examples: tuple[RetrievedExample, ...]
    answer_text: Text

    @property
    def rule_ids(self) -> tuple[str, ...]:
        return tuple(
            rule.rule_id
            for rubric in (self.global_context, self.exercise)
            for rule in (*rubric.official_rules, *rubric.inferred_rules)
        )

    @model_validator(mode="after")
    def check_references(self) -> Self:
        require_unique(self.rule_ids, "rule_id")
        require_unique((criterion.criterion_id for criterion in self.exercise.criteria), "criterion_id")
        require_unique((example.example_id for example in self.retrieved_examples), "example_id")
        for example in self.retrieved_examples:
            if example.total > self.exercise.max_score:
                raise ValueError(
                    f"example {example.example_id}: total exceeds max_score ({self.exercise.max_score})"
                )
        return self


class GradeProposal(Record):
    """Structured scoring recommendation returned by the grader."""

    model_config = ConfigDict(
        title="Grade proposal v2",
        json_schema_extra={"$schema": JSON_SCHEMA_DRAFT},
    )

    total: Score = Field(description="Proposed total points. The upper bound is exercise.max_score.")
    rationale: Text = Field(description="Brief explanation grounded in the submitted answer.")
    rule_ids: tuple[Identifier, ...] = Field(
        description="Supplied official or inferred rule IDs used in the grade.",
        json_schema_extra={"uniqueItems": True},
    )
    example_ids: tuple[Identifier, ...] = Field(
        description="Supplied retrieved example IDs used in the grade.",
        json_schema_extra={"uniqueItems": True},
    )

    @model_validator(mode="after")
    def check_citations(self) -> Self:
        require_unique(self.rule_ids, "cited rule_id")
        require_unique(self.example_ids, "cited example_id")
        return self

    def validate_for(self, context: GradingContext) -> None:
        """Check the point cap and citation membership against the request."""
        if self.total > context.exercise.max_score:
            raise ValueError(f"total exceeds max_score ({context.exercise.max_score})")
        unknown_rules = set(self.rule_ids).difference(context.rule_ids)
        if unknown_rules:
            raise ValueError(f"unknown rule_ids: {', '.join(sorted(unknown_rules))}")
        unknown_examples = set(self.example_ids).difference(
            example.example_id for example in context.retrieved_examples
        )
        if unknown_examples:
            raise ValueError(f"unknown example_ids: {', '.join(sorted(unknown_examples))}")
