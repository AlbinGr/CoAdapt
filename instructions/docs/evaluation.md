# Evaluation plan

Evaluation follows the [build order](../PLAN.md#build-order). The prompt milestone checks that grading inputs and scenario definitions can be reviewed. A static grading run checks output validity and agreement on a few synthetic examples. The research evaluation begins once the simulator, confirmed cases, and versioned instruction updates produce comparable records. The [project description](../project_description.pdf) defines the study and its success criteria.

## Records and reference grades

The run harness fixes the dataset and split, ordered cases, method, seed, model settings, prompt and rubric versions, and scenario. Archive the opening scores, teacher decisions, case status, dialogue, rule sequence, and replay outcomes as those components are added. Capture inference failures, tokens, time, and available resource measurements.

The evaluator reads archived records and joins authorized simulation truth by run and case ID. External references are linked by dataset version and answer ID with their source scale and provenance. Keep the clean simulator score, intended target under the relevant standard, observed teacher score, authorized final grade, and independent labels distinct where available. The measured reference determines what an agreement score means.

Archive evaluation can regenerate reports without model calls. For a protocol requiring new predictions, create a separately tracked run from a frozen model and instruction snapshot. Keep missing scores and unresolved cases in full-stream coverage. Report the eligible denominator for each metric and the causes of missing data.

## Research measures

| Measure | Test |
| --- | --- |
| **K1 · Alignment** | Compare grades from the frozen learned instructions alone with the teacher's intended scores on held-out answers. Report MAE, quadratic weighted kappa where the ordinal scale supports it, and change over time. |
| **K2 · Detection and handling** | Match alerts to labelled mistakes, changes of standard, and hidden criteria under a declared matching policy. Report F1 by event type, handling accuracy, false alarms, contamination, and adaptation delay. |
| **K3 · Workload** | Compare confirmations, corrections, questions, and replay or regrading reviews with manual grading. State the action costs and report sensitivity and break-even. |
| **K4 · Personalization** | On held-out answers, compare the same fixed grader using the intended teacher's inferred instructions, official rubric only, and another teacher's inferred instructions. Run these predictions without teacher interaction or retrieval. |

Secondary measures include retention of confirmed cases after edits, fidelity and compactness of learned rules, criterion-profile accuracy, and cost per answer.

## Comparisons by stage

The proposed benchmarks are ASAP-SAS for short-answer scoring and SciEntsBank for criterion annotations and the rule-based simulator. Use the bundled proofs for development and check dataset access, question materials, and scoring scales when moving to the research benchmark. [Project description](../project_description.pdf)

- **Static baseline.** Score the same items with the official rubric and compare to reviewed targets where available. Report valid-output and unresolved counts alongside score differences. Verify one hand-calculated example before comparing methods.
- **Controlled simulation.** Start with a clean teacher and one change at a time. Compare the observed teacher stream, rubric-only assistant, and learning from every correction. Match conditions by answers, initial profiles, and exogenous events. Repeat runs with pinned seeds.
- **Adaptive benchmark.** Add graded anchors and other learning or detection baselines from the proposal. Use rule-based and independent-family LLM simulators, teacher-comment and silent conditions, and ideal criterion features to isolate diagnosis from feature extraction. Ablate case retrieval, precedent validation, replay, or targeted questions separately. Use held-out answers and teachers, and report uncertainty at the stream level.

Use matched answer pairs from the [teacher-bias catalog](teacher-biases.md) to test whether a scoring change follows the targeted feature. Audit the clean scorer on the same pairs to measure any sensitivity already present before the simulated effect.
