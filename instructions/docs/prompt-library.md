# Grading prompt library

A grading request combines the official exam-wide prompt, any active global inferred rules, the exercise and its reference solution, exercise-specific rules, retrieved graded examples, and one submission. A versioned output schema defines the grade proposal. The same templates support official-only grading by using empty inferred-rule and example lists.

Open the [prompt preview notebook](../prompts/preview.ipynb) to see the dataset, resolved context, exact messages, response schema, and an expected grade. The notebook uses the bundled proofs and preselected examples. Its saved output is available for review, and its cells can be rerun with the local Python environment that provides the [data package](../../src/data/README.md).

## What goes into a request

| Part | Context field | Source |
| --- | --- | --- |
| Official global prompt and rubric | `global.official_instructions`, `global.official_rules` | Versioned exam instructions and shared official rules. These are the exam-wide grading prompt inside the system message. |
| Global inferred rules | `global.inferred_rules` | Active, reviewed rules scoped to this teacher and exam. |
| Exercise | `exercise.question`, `exercise.reference_solution`, `exercise.max_score` | The selected question, optional sample solution, and point cap. Use `null` when the solution is unavailable. |
| Exercise-specific rules | `exercise.official_instructions`, `exercise.official_rules`, `exercise.inferred_rules`, `exercise.criteria` | Official question materials, reviewed rules for this exercise, and effective official criteria from the exam data layer. |
| Retrieved graded examples | `retrieved_examples[]` | A bounded list of eligible precedents projected to `example_id`, `answer_text`, `total`, and optional rationale expressed as a string or `null`. |
| Submission | `answer_text` | The answer being graded. Its ID and split stay in run metadata. |
| Structured output | `total`, `rationale`, `rule_ids`, `example_ids` | A score proposal with a short evidence-based explanation and citations to the supplied rules or examples used. |

A rule has a stable `rule_id`, a `target_key`, readable `text`, and optional scalar `parameters`. Use `null` for absent optional text and `[]` for absent rules, criteria, or examples. Review cases with insufficient scoring guidance before a grading run.

## Pydantic models and schema exports

`GradingContext` and `GradeProposal` in `data.prompts` define the contracts. The [context JSON Schema](../prompts/schemas/grading_context/v1.json) and [output JSON Schema](../prompts/schemas/grade_output/v2.json) are exports of `model_json_schema()`. The preview notebook uses both models directly. [Pydantic model definitions](../../src/data/prompts.py)

Regenerate the versioned JSON copies from the repository root when revising the models.

```sh
uv run --locked coadapt-data schema grading-context > instructions/prompts/schemas/grading_context/v1.json
uv run --locked coadapt-data schema grade-output > instructions/prompts/schemas/grade_output/v2.json
```

## Prompt data and selection

| Artifact | Fields and use |
| --- | --- |
| Official dataset | Reuse the current exam and answer contracts. `LearnerInput` supplies the selected question, answer text, exam guidance, and effective criteria. Pin the dataset and rubric versions. [Data schema](data-schema-v1.md) |
| Inferred rule snapshot | Key by dataset ID/version, exam ID, teacher ID, and rule-set version. Store an effective case sequence and scoped rules. Each rule has the rubric fields above, a nullable question ID for scope, an approval reference, evidence case IDs, and any rule IDs it explicitly supersedes. Render only rules active for the case. |
| Precedent index | Link each stable example ID to a confirmed case, answer and grade record. Keep dataset, teacher, question, case sequence, rubric version, inferred rule version, and criterion profile where available. The final grade supplies the example points and optional rationale. |
| Prompt catalog | Each record carries a prompt ID, version, message role, and template text. [Catalog](../../datasets/prompts/catalog.v1.json) |
| Synthetic supplements | Scoped inferred rules and graded examples keyed by ID and tied to the exact exam revision. [Proof supplements](../../datasets/prompts/synthetic_proofs/v1.json) |
| Expected grades | Authored outputs used by the notebook for validation. [Expected grades](../../datasets/prompts/synthetic_proofs/expected.v1.json) |

Resolve rule conflicts before rendering. Include compatible rules across scopes. When a reviewed rule explicitly supersedes another, render the applicable rule and record the supersession in the run. If official prose still conflicts with the resolved rules, review the grading materials before continuing. Use unique rule IDs across all rendered lists. Keep private simulator rules and evaluation labels in their restricted stores.

Retrieve from confirmed, authorized cases for the same teacher, dataset version, and exercise that precede the current case. Require a compatible grading standard and point scale. Exclude the current answer, its variants, and held-out targets from the example pool. Rank by similarity on comparable rubric criteria when profiles are available. Start with reviewed anchors when they are unavailable. Use a configured count and token budget, break ties by stable example ID, and record the selected order and retrieval configuration. Use an empty list at cold start or when retrieval is disabled. Example scores illustrate how the rubric was applied to earlier answers.

## YAML configuration

The configuration selects the exam source and its revision, prompt catalog, system and task prompt versions, and output schema version. The exam supplies the official rubric. An answer ID is optional in the exam configuration and required when rendering one request. For an enriched run, select a supplemental dataset and the exact inferred rule and example IDs to include. The example list also sets their order in the request. Omitted lists default to empty.

Paths resolve relative to the YAML file. The loader validates the selected dataset, template roles and placeholders, rule scope, and example eligibility before rendering. The current output contract is v2. The catalog preserves the earlier templates for reference. [Official-only config](../../src/data/configs/official_only.yaml) · [Config with precedent](../../src/data/configs/with_precedent.yaml) · [Config loader](../../src/data/prompt_config.py)

The plain-grader config points to the full processed JorGPT English v3 exam and supplies a generic partial-credit rule. Use `coadapt-data grading-request --set answer_id=ID` to preview one submission with its exercise and reference solution. The optional `reference_grades` path only identifies the restricted source reference records; it is not used to render requests. [JorGPT base config](../../src/data/configs/base_config.yaml) · [CLI usage](../../src/data/README.md#preview-the-plain-grading-request)

## Rendering and validation

1. Load the pinned exam and answer. Resolve the applicable rule snapshot and retrieve eligible examples. Assemble the payload with `GradingContext.model_validate()`, which checks the field types, unique IDs, and example scores against the exercise point cap.
2. Serialize the context with `model_dump(mode="json")`. Fill `{global_context_json}` with the resulting `global` block and `{output_schema_json}` with the selected Pydantic model's JSON Schema. Render the system message with the configured catalog entry.
3. Fill `{exercise_context_json}` with a JSON object containing `exercise`, `retrieved_examples`, and `answer_text`. Render the task message with its configured catalog entry.
4. Parse the response with `GradeProposal.model_validate_json()`, or use `model_validate()` for an already decoded object. Call `proposal.validate_for(context)` to check the exercise point cap and citation membership. Empty citation lists are valid. Record invalid responses as failures. The teacher authorizes the final grade. [Inference design](inference.md)

The static grader can use these templates with just the official data. The adaptive grader adds the approved rules and retrieved examples through the same contract. Pin the template and schema versions and hashes in each run. Record the dataset and rubric versions, the rule snapshot and resolution, and the ordered example references alongside the model settings.

## Acceptance checklist

- Preview both example cases and verify the official-only and enriched contexts, message roles, and output shape.
- Review output targets for full credit, partial credit, and alternative valid answers. Cover an exercise without a reference solution when sufficient rubric guidance is available.
- Verify empty optional blocks, wrong-scope rules, conflicting rules, and ineligible example references before enabling live inference.
- Review one global and one exercise-specific teacher scenario for later simulation. [Starter scenarios](teacher-biases.md#first-scenarios)
