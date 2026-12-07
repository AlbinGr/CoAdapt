# Independent post-run evaluation

Status: implementation specification for `coadapt.evaluation`, a component of the single package in [PLAN.md](../PLAN.md#start-with-one-package). [STRUCTURE.md](../STRUCTURE.md#4-independent-evaluation-and-experiment-flow) shows where it sits outside live grading.

## Role and boundaries

The benchmark harness answers which runs to execute. The **post-run evaluator** answers how to measure the results. It is not a grader or LLM judge: it reads the case history log and separately authorized references, joins them by `run_id` and `case_id`, and writes metrics and reports. It cannot change a grade or send private data or results back to the assistant. The harness, CLI, or notebook can call the same public API.

The evaluator accepts immutable records and authorized references. It does not download datasets, generate simulator streams, modify the learner's standards/cases, or inspect simulator internals. It may request new held-out predictions through an explicitly injected, frozen prediction interface when the selected protocol requires them. Those calls have their own run namespace, configuration, telemetry, and artifacts.

Two execution modes are explicit:

- **Archive evaluation (first slice):** compute metrics from existing records. It makes no model calls and does not run the learner or simulator again.
- **Active protocol (later):** generate specified held-out predictions or robustness variants in a separately tracked child run, then evaluate the immutable bundle. Use a frozen rule/model snapshot, separate inference scope, and a LangGraph protocol only where branching/checkpointing is needed.

## Start with three files

| File in `coadapt/evaluation/` | Responsibility |
| --- | --- |
| `bundle.py` | Read immutable run records and permitted references; validate IDs, scope, split, and coverage |
| `metrics.py` | Pure calculations for initial-grade error, unresolved rate, dialogue effort, and usage |
| `report.py` | Write machine-readable results and a readable summary |

Metric functions do not load models or global state. Add a protocol or comparison module when a second study needs it. An active model-based protocol is not a side effect of calculating a metric.

## Public contracts

### EvaluationBundle

The input schema contains:

- Bundle/schema version, domain/task/decision schema, run/method/stream/seed identifiers, and ordered item IDs.
- Separate assistant initial prediction, teacher opening score, and teacher-authorized final grade; case status, recorded failures, visible dialogue, and workload events.
- Versioned inferred-rule snapshots and their effective scope; profile and replay artifacts only for methods that use them.
- Optional reference decisions, labelled simulator events, human annotations, and intended-standard snapshots, each with authorization scope, source, version, and applicable time/item interval.
- Frozen split/preprocessing/resource/model/protocol configuration references.
- Token/time/resource/energy and known-price records, including coverage and cache/attempt provenance.

Read references from the [restricted data layout](../PLAN.md#data-and-dataset-layout). Resolve each external grade against the pinned dataset ID, version, and answer ID; never join on answer text or the source row number. Match simulator events by run and case ID. Distinguish a simulator clean score, an independent reference score, and teacher authorization; the last measures agreement, not independent correctness. A clean LLM score is the pre-perturbation model output, not proof of correctness. Report missing references explicitly. A real-teacher bundle can still support workload, efficiency, and agreement without simulation truth.

### Metric and MetricResult

The planned interface is `Metric.evaluate(bundle, config) -> Sequence[MetricResult]`. A plugin declares its ID/version, accepted decision schemas, required references/artifacts, units, and aggregation rules.

Every result records:

- Metric ID/version, config hash, domain/protocol/run/group scope.
- Value and unit, with numerator/denominator or support where meaningful.
- Status: `ok`, `unavailable`, `not_applicable`, or `failed`, with a reason.
- Coverage: full sequence size, eligible/scored/failed/pending/missing-reference counts.
- Reference/input provenance and any uncertainty interval/method.

Never substitute zero for missing data, apply ordinal metrics to nominal decisions, or silently discard pending/failed cases. A metric may compute on eligible records, but it must report that denominator beside full-sequence coverage and justify exclusions.

### EvaluationProtocol

A protocol declares the study's frozen inputs, comparison conditions, metric suite, aggregation/statistical policy, workload assumptions, and optional prediction tasks. `Evaluator.evaluate(...)` dispatches archive-only suites; `Evaluator.run_protocol(...)` explicitly executes an active study. Both return versioned results and artifact references through one public evaluator facade.

This is a proposed API contract, not a claim that these functions are implemented.

## Initial evaluation suites

First, hand-check a synthetic archive: one initial suggestion of `3/4` and teacher final of `3.5/4` gives `0.5` points of absolute disagreement. A second, unresolved case has no final score; report one eligible decision pair out of two cases and one unresolved case, not a second error of zero. Export that report with no model or simulator running.

| Suite | Project question | Requirements |
| --- | --- | --- |
| Alignment / K1 | How close are initial suggestions to teacher decisions and independent references? | Report each reference separately; use MAE on compatible numeric scales and quadratic weighted kappa only on compatible ordinal categories |
| Detection/handling / K2 | Are mistakes, hidden criteria, and standard changes detected and resolved appropriately? | Labelled events, fixed temporal matching/windows, handling outcomes, false alarms |
| Workload / K3 | Is interaction cheaper than manual work under declared assumptions? | All action events, replay/regrading reviews, manual comparator, sensitivity and break-even analysis |
| Personalization / K4 | Do learned instructions generalize to held-out items for the intended supervisor? | Frozen instructions/model, held-out split, no retrieval or supervisor interaction; official/other-supervisor comparisons |
| Rule fidelity | Is the assistant learning the teacher's rules? | Compare inferred and private rule snapshots at the same effective case and scope; report target-level precision/recall, numeric error for matched parameters, and cases to recover after a change |
| Robustness/component quality | Which module or assumption causes failures? | Profile/evidence references where available, declared invariances, replay retention, instruction-size/stability definitions |
| Efficiency | What did each method/component cost? | Physical versus logical tokens, wall/task timing, client/server resource/energy coverage, valid pricing when known |

Support alternative decision schemas through different plugins. Classification, pairwise preference, or structured-review tasks supply matching validation and metric definitions rather than reusing grading metrics unmodified.

C1/K4 predictions are generated outside the online learner with the frozen learned instructions alone. Do not reuse a retrieval-augmented online answer as that test prediction. Evaluate valid original historical standards separately where a standard change makes earlier and current targets different.

Start with prompted simulation and scripted dialogue. Add rule-based exact-reference and independent-family LLM conditions later, separately from silent-teacher and ideal-feature variants. Distinguish an alert about a possible inconsistency from a claim about intent. Analyze synthetic-only bias audits on matched answers as a separate protocol; protected attributes are not inputs to live graders.

## Comparison and missing-data policy

- Freeze event matching, metric conventions, action costs, split rules, comparison groups, and statistical procedures before confirmatory execution.
- Start with teacher-only, rubric-only assistant, and adaptive assistant. Match methods on items, initial teacher rules, exogenous scenarios, and seeds; preserve method-dependent interactions and workload.
- Respect within-stream dependence when computing uncertainty. Do not treat all cases in one evolving stream as independent replicates.
- Show trajectories, adaptation delay, false alarms, contamination, pending backlog, and coverage beside aggregate scores.
- Declare zero-event/zero-denominator conventions and edge cases explicitly; keep raw counts so alternative valid summaries can be reconstructed.
- Deduplicate physical inference and resource intervals using original execution IDs. A cached response retains logical tokens; a reused response does not generate new tokens/energy for every consumer.
- Keep online learning, simulator generation, active evaluation inference, and reporting costs separate, as well as any documented combined total.

## Records, documentation, and verification

Each evaluation creates a tracked child run or a linked standalone run with bundle checksums, metric/plugin/protocol versions, config and reference hashes, uncertainty definitions, outputs, completeness, errors, and reproduction command. Reports are regenerated from these records. Preserve the full dependency closure of required artifacts.

Maintain metric data dictionaries, units, denominator conventions, supported schemas, reference requirements, example inputs/results, and change notes with each plugin. Re-evaluating old runs with a changed metric version creates a new linked result rather than overwriting the old report.

Required tests cover hand-calculated synthetic examples, ordinal/categorical schema validation, event matching, workload sensitivity, cache/attempt deduplication, missing references, full-sequence coverage, stream-aware comparisons, and report reconstruction. Import-boundary checks must demonstrate archive evaluation without simulator/benchmark imports. Active protocols must demonstrate no retrieval/supervisor input in the C1 test and no writes to the learner's memory.

Python dependencies and execution use uv. Pure-metric tests require no GPU, serving credentials, hosted tracing service, or source dataset download. Protocol/model smoke tests are explicitly separated from ordinary CI.
