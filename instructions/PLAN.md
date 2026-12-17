# CoAdapt implementation plan

## 1. Purpose and scope

Learn teacher-specific grading instructions that a fixed LLM can apply on held-out short answers. Check teacher feedback against precedent so that isolated mistakes, hidden criteria, and changes of standard are handled before they alter the learned instructions. Measure alignment, detection, personalization, and teacher workload. The teacher authorizes grades and separately reviews rule changes and historical regrades. The research claims, work packages, and follow-on scope come from the [project description](project_description.pdf).

## Build order

| Stage | Deliverable | Acceptance check |
| --- | --- | --- |
| Available | Exam, answer, and grade contracts, dataset intake, and local inspection | Read the synthetic proofs fixture and project one answer with its official grading context. [Data schema](docs/data-schema-v1.md) |
| 1 · Prompt library | Global and exercise templates, context and output schemas, scoped rule inputs, example inputs, and a preview notebook | Render official-only and enriched contexts from the same template versions. Review expected grades and one global and one exercise-specific bias scenario. [Checklist](docs/prompt-library.md#acceptance-checklist) |
| 2 · Static grading | One structured model call per answer using the official rubric | Score the fixture, check score bounds and rule references, and record prompt and model versions, usage, and failures. [Inference design](docs/inference.md) |
| 3 · Teacher simulation | A clean teacher profile and controlled deviations | Reproduce intended and observed score records for a fixed case order, profile, and seed. Keep the scenario truth restricted. [Scenario contract](docs/teacher-biases.md#scenario-record) |
| 4 · Co-adaptation | Independent opening grades, teacher decisions, graded precedent, and rule replay | Exercise agreement, disagreement, and an unresolved case. Check that replay exposes affected historical grades and that case and rule approvals are separate. [Case workflow](docs/workflows.md#case-workflow) |
| 5 · Research evaluation | Matched baseline and adaptive runs on public short answers | Measure the four research outcomes on held-out cases and teachers, with repeated runs, ablations, and reproducible reports. [Evaluation plan](docs/evaluation.md) |

## Current milestone

The versioned templates, schemas, and synthetic preview cover official-only and enriched grading requests. Review full credit, partial credit, an alternative valid method, and grading with a missing reference solution. Confirm the fixture's bonus policy before using alternative proofs as matched examples. Prepare the two scenario controls with reviewed scores and document the expected change in each. The next stage verifies the first structured inference call. [Prompt preview](prompts/preview.ipynb) · [Starter scenarios](docs/teacher-biases.md#first-scenarios)

## Data and dataset layout

- `datasets/<dataset_id>/source.json` records source versions, access requirements, and payload identities. [Dataset guide](../datasets/README.md)
- `src/data/` owns the existing exam, answer, grade, and one-answer grading records. [Data package](../src/data/README.md)
- Raw downloads and processed drafts use the ignored local data directories. Review missing task or rubric materials and freeze the dataset version before using it in a research run. Store restricted labels, private simulation truth, and run archives in scope-appropriate local storage. [Processing guide](../src/data/processing/README.md)

## Decisions by stage

| Before | Decide |
| --- | --- |
| Static grading | The initial model and backend, validated output format, and synthetic smoke-test targets. |
| Simulation and dialogue | Intended teacher profiles, scenario magnitudes, comparison tolerance, and dialogue limits. |
| Public benchmark | Data access and approved releases, overlap and splits, evaluation baselines, workload assumptions, and measurement coverage. |

See the [development guide](docs/development.md) for verification and recording conventions.
