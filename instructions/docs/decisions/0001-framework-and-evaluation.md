# LangGraph orchestration, LangChain integration, and independent evaluation

Status: accepted framework and evaluation ownership decision (2026-11-17). The planned first slice below reflects [MY_STRUCTURE.md](../../MY_STRUCTURE.md) and the later authoring workbench proposal.

## Decision

- LangGraph owns stateful workflow composition, conditional routing, supervisor interruption/resumption, and checkpoint integration.
- LangChain provides task/model integration through the configured inference gateway. The baseline uses one structured prompted call for each grader; tool use and model judges are later options.
- Project-owned services enforce the case lifecycle and separate teacher approval of final grades and inferred-rule changes. The baseline checks conflicts and previews affected cases; the later case-validated method adds full replay before activation.
- `coadapt.evaluation` accepts immutable authorized records and runs without the live grader or simulator. It owns metrics and reporting.
- `coadapt.datasets` owns dataset normalization and approved snapshots. `coadapt.experiments` owns run setup and scheduling; it calls the evaluator rather than reimplementing metrics.
- The simulator uses a prompted grader with private rules and scripted dialogue. A real teacher can later supply an independent opening grade and dialogue actions through the same interaction port. Private simulator truth is excluded from learner prompts, state, tools, checkpoints, banks, caches, and callbacks.
- A thin local authoring client generates and reviews structured input drafts through headless services. Only approved versions enter a run. Runtime inferred rules belong to the assistant and are not edited through input authoring.
- Every execution path keeps uv, mandatory telemetry, pinned input versions, complete archives, and maintained documentation.

## Consequences

Graph factories, node bindings, state schemas, framework/provider versions, and checkpoint compatibility become part of reproducibility. Node re-entry and cross-store recovery require explicit idempotency; checkpointing alone does not guarantee exactly-once inference or domain writes.

Metric calculations remain independently testable. The first evaluator is a read-only consumer of run records, joined to authorized references after the run. It does not call either grader, alter grades, or return truth to the assistant. Later active protocols may use their own workflow and inference scope.

The architecture uses one distribution and one Python package, with component modules and explicit visibility boundaries. The [repository layout](../../PLAN.md#3-proposed-repository-structure) keeps experiment scheduling, data intake, live grading, and post-run analysis independently testable. Hosted tracing is optional; local run records remain authoritative.

Baseline and details: [MY_STRUCTURE.md](../../MY_STRUCTURE.md), [workflow design](../workflows.md), [evaluation design](../evaluation.md), [component graphs](../../STRUCTURE.md), [implementation plan](../../PLAN.md).
