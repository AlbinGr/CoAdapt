# Research architecture: teacher-AI co-adaptation in grading

The project studies whether a grading assistant can learn a teacher's implicit grading rules, improve consistency across similar answers, and distinguish mistakes or drift from intentional changes in the rubric. It also studies the reverse direction: when does evidence from the assistant lead the teacher to reconsider a grade or a rule? **The teacher owns the final grade; the assistant proposes, explains, and flags cases for review.**

**First milestone:** run one small synthetic exam with two simulated teacher profiles and total scores only. Both graders start with a simple prompted LLM that returns structured output. Teacher dialogue stays scripted and uses the same typed actions a human teacher would use. Defer weighted criteria and simulated bias.

## Data model and ingestion

Use versioned, validated contracts (for example, Python Pydantic models). Store stable IDs and immutable versions so a grade can be traced to the exact answer, rubric, and rules used at the time.

| Record | What it stores |
| --- | --- |
| `GlobalTask` | An exam, survey, or other activity; instructions, shared official rubric, and grading conventions. |
| `AtomicTask` | A question or exercise within a global task; prompt, official local rubric, reference answer if available, and maximum score. |
| `Answer` | An answer ID, atomic-task ID, answer content, and source reference. The grading view excludes learner identifiers and audit metadata. |
| `TeacherProfile` | A teacher ID, initial individual rules, dialogue policy, adaptability, and optional fault settings. In simulation this record is private. |
| `RuleSet` and `Rule` | A versioned set of official, private teacher, or assistant-inferred rules for one global task. A rule has an ID, a stable target key for the requirement it affects, global or atomic scope, readable text, and optional typed parameters with units (e.g. `bonus_points: 0.5`). Inferred rules also record evidence and review status. |
| `Criterion` | Optional rubric dimension with a stable key, global or atomic scope, point cap, and relative weight. A rule may target a criterion or apply without one. |
| `GradingCase` and `Grade` | A case links one answer to one teacher in one run. A grade carries the total, optional criterion scores, a short rationale with rule references, and the versions used. Preserve the assistant's initial suggestion, the teacher's opening grade, and the teacher-authorized final grade separately. |
| `CaseEvent` and `RunManifest` | An append-only event records a prediction, turn, decision, state change, or failure with its case ID and sequence number. The manifest fixes the inputs and configuration for the run. |

```mermaid
erDiagram
    GLOBAL_TASK ||--|{ ATOMIC_TASK : contains
    GLOBAL_TASK ||--o{ RULE_SET : scopes
    ATOMIC_TASK ||--o{ ANSWER : receives
    TEACHER_PROFILE o|--o{ RULE_SET : owns
    RULE_SET ||--o{ RULE : contains
    ANSWER ||--o{ GRADING_CASE : is_reviewed_in
    TEACHER_PROFILE ||--o{ GRADING_CASE : reviews
    GRADING_CASE ||--o{ CASE_EVENT : records
```

Ingest one source format first. Normalize IDs and point scales, validate references and required fields, and retain provenance for each imported, generated, or reviewer-supplied value. For a missing rubric or other material field, either request it or generate a **draft** for review. Do not start a run with unresolved required inputs or substitute a plausible value silently. Snapshot the approved dataset and the review decisions.

Optional learner metadata for bias research belongs in a separate access-controlled evaluation dataset keyed by answer ID. Start with synthetic group labels; do not infer protected attributes or pass them to assistants or production graders. Use real learner data only under an approved research and data-handling protocol.

### Rule resolution and optional criteria

- **Proposed precedence for rules targeting the same requirement:** individual atomic > individual global > official atomic > official global. The simulator uses its private individual rules; the assistant substitutes its own active inferred rules. Unrelated rules still apply. Reject ambiguous conflicts rather than breaking ties by prompt order.
- **Importance is not precedence.** Give simulated rules optional `importance` and `certainty` values from 0 to 1. Use them, evidence strength, and teacher adaptability in the dialogue policy. For example, a teacher might ask for stronger evidence before changing a rule they consider important and are certain about. Keep these private values separate from the assistant's confidence in its own inference.
- **Total-only first, weighted criteria later.** Resolve shared criteria and any exercise-specific overrides by criterion key. For weighted grading, require a bounded score for each active criterion, normalize positive weights to sum to one, and compute `total = max_score * sum(weight * earned_points / criterion_max)`. A rule such as a `-0.5` grammar deduction adjusts the raw score of the `grammar` criterion once before aggregation. Validate bounds and use a documented rounding policy. Criteria inferred from rules are proposals: review and version them before use; never change the grade scale implicitly.

## Components and orchestration

The assistant and simulated teacher first grade the same answer independently. LangGraph records both opening scores before sharing either one. It then routes the assistant's suggestion and evidence to the teacher, and the teacher's questions, clarifications, or decision back to the assistant. They can go back and forth for several turns, but only the teacher can authorize the final grade. The arrows below show messages routed through LangGraph, not direct access to each other's rules.

```mermaid
flowchart LR
    CASE["Same answer and official rubric"]
    subgraph ASSISTANT["AI assistant"]
        AR["Inferred rules"] --> A["Suggest a grade and discuss"]
    end
    subgraph TEACHER["Simulated teacher"]
        TR["Private teacher rules"] --> T["Grade, respond, and decide"]
    end
    CASE --> A
    CASE --> T
    T -->|"Opening grade, feedback, final decision"| A
    A -->|"Suggested grade, evidence, questions"| T
```

**Recommendation: start with a workflow and add agentic decisions inside selected nodes.** Use LangGraph for typed state, explicit routing, turn limits, and checkpoints at teacher interactions. Keep graders, comparators, and rule services callable without LangGraph for unit tests. The same node can use a scripted policy, structured LLM call, or bounded agent configured for that run. Model outputs are proposals: validation, grade finalization, and rule activation remain explicit transitions. Retry and resume must not duplicate events or decisions.

**Baseline grading:** Use one LLM call per grader with the question, answer, maximum score, and the resolved rubric for that grader. Request a structured response with `total`, a brief `rationale`, and the `rule_ids` cited. Validate the response against the grade schema, score bounds, and available rule IDs. If validation fails or the model times out, record the failure and leave the case for review; do not substitute a grade. No agent, tool calls, or second model judge is needed for the baseline.

### Case records and post-run analysis

- **Case history log (the case ledger):** A run's chronological record, with each entry linked to a grading case (one answer for one teacher). It holds opening grades, dialogue, decisions, and references to the rule versions used. LangGraph appends events without overwriting earlier entries. The assistant's case memory can read permitted past cases from this log, but its inferred rules and the simulator's private data are stored separately.
- **Post-run evaluator (the offline evaluator):** A research analysis script that runs after grading, not another grader or judge. It matches the case history log to the private simulator log by run and case ID to check, for example, whether the assistant caught a deliberately injected 0.5-point error. It can also compare saved versions of the assistant's inferred rules to the teacher's private rules. It produces [research metrics](#experiment-management-and-evaluation) without changing grades or feeding private data or results back to the assistant. Here, *offline* means outside the live grading workflow.

### Teacher simulator (digital twin)

The teacher adapter receives a grading case or an assistant message and returns a typed grade or dialogue action. A human-facing adapter can use the same contract without the simulator's private configuration.

| Component | Responsibility |
| --- | --- |
| Digital twin router | Dispatch `grade_case` and `respond_to_assistant` requests; read and update teacher-scoped private memory. Publish only the teacher's visible grade, explanation, or action. |
| Grader | Prompt the LLM with the resolved official and private individual rules. Share the opening score and a visible explanation, not private rule IDs or state. An optional judge can later flag rule or evidence mismatches; it does not finalize grades. |
| Error and drift engine (optional) | Model isolated score noise separately from gradual or conditional scoring drift, such as stricter treatment of a recurring error without an explicit rubric edit. Use seeded, independently configurable policies. |
| Rule-change engine (optional) | Make a discrete, versioned change: add, retire, replace from a rule bank, or edit text or numeric parameters. Apply scenario-scheduled changes before opening the affected case; changes agreed during dialogue take effect for later cases. |
| Bias injector (optional, offline only) | Simulate a controlled, configurable disparity using synthetic group labels. Keep this component disabled by default and unavailable to the assistant and human-facing grader. |
| Dialogue policy | Start with scripted responses to evidence, repeated disagreement, and the importance of the rule. The teacher can concede an error, ask a follow-up, clarify an existing preference, explicitly change a rule, or keep the grade. A grade correction is not automatically a rule change. |

For fault-injection runs, record the clean grade under the current private rubric before applying noise, drift, or synthetic bias. Use a configured update order and log each adjustment, its trigger and parameters, and the resulting score privately. If criteria are enabled, target an applicable criterion and recompute the total. The visible grade is the opening proposal, not a pre-authorized final grade.

### AI assistant

| Component | Responsibility |
| --- | --- |
| Assistant grader | Prompt the LLM with the official rubric and active inferred rules, without private teacher rules or intentional fault injection. Record the validated initial prediction before seeing the teacher's grade. |
| Comparator | Compare scores within a configured tolerance and check criterion-level differences when criteria are enabled. Surface relevant rules and comparable cases. Treat possible noise, drift, or a new rule as competing hypotheses, not diagnoses from a single mismatch. |
| Case memory | Retrieve permitted prior cases for the same teacher and task from the case history log, with rule versions and rationale. Start with exact matches and structured filters, then test retrieval-augmented generation (RAG) as a separate extension. Do not include future cases, private logs, or protected attributes. |
| Inferred rules | The assistant owns this versioned rule set, scoped to a teacher and task. Its grader reads only the active version. A pending rule change does not affect a grade. |
| Inferred-rule engine | Propose an add, edit, or retire operation with scoped evidence (case IDs and teacher feedback). Keep a hypothesis with insufficient evidence pending. An unexplained override is evidence of disagreement, not a rule. |
| Coherence and impact reviewer | Check conflicts and score bounds, and preview which older grades could change under a candidate rule. An optional LLM judge may flag semantic issues that deterministic validation cannot resolve. Flag affected cases for review; do not silently regrade them. |

## Case workflow and rule updates

```mermaid
flowchart TD
    OPEN["Open case and pin rubric versions"] --> PREDICT["Record independent assistant suggestion"]
    PREDICT --> PROPOSE["Collect teacher opening grade"]
    PROPOSE --> COMPARE{"Grades agree within tolerance?"}
    COMPARE -->|Yes| CONFIRM["Ask teacher to confirm"]
    COMPARE -->|No| DISCUSS["Present discrepancy and rubric evidence"]
    CONFIRM --> WAIT["Wait for teacher action"]
    DISCUSS --> WAIT
    WAIT --> ACTION{"Teacher action"}
    ACTION -->|Confirm, accept, or override| FINAL["Validate and record final grade"]
    ACTION -->|Ask or clarify| LIMIT{"Another turn allowed?"}
    LIMIT -->|Yes| RESPOND["Record evidence and respond"]
    RESPOND --> WAIT
    LIMIT -->|No| REVIEW["Mark unresolved for manual review"]
    ACTION -->|Timeout| REVIEW
    FINAL --> LEARN["Review rule candidates for future cases"]
```

1. **Open and compare.** In the baseline, process one case at a time per teacher and task. Pin the rubric and active rule versions, and keep each opening score hidden from the other party until both are recorded. Even in agreement, the teacher confirms an explicit final score; a tolerance only determines how to route the case.
2. **Discuss and decide.** At any turn the teacher may confirm their score, accept the latest assistant suggestion, or override with a valid score, with or without a rationale. They may also ask a question or clarify a rule without finalizing. The assistant cites evidence for its position and may revise its suggestion when new evidence warrants it. If the turn budget expires or a teacher response times out, preserve the transcript and route the case to manual review without inventing a final grade.
3. **Learn for the next case.** Use the transcript and relevant prior cases to propose a rule patch. Check its scope, conflicts, numeric bounds, and impact on older cases. Only explicit teacher approval activates a new inferred-rule version in the initial workflow. A rule approval is distinct from a grade decision. Older grades stay unchanged unless the teacher authorizes a new, linked grade revision.

**Example:** The assistant suggests `3/4`; the teacher gives `3.5/4` and clarifies that an alternative proof earns the reasoning bonus. The current case can close at `3.5/4` by teacher override. The assistant can then propose a question-specific rule for the alternative proof, preview the effect on earlier answers, and apply it to future cases only after review.

## Experiment management and evaluation

Give each run a unique directory, e.g. `grading_v001_2026-11-25T132331Z` (`<name>_<version>_<UTC timestamp>`). Replay the workflow with recorded model outputs rather than expecting a new LLM call to return the same score:

- **Inputs and configuration:** approved dataset snapshot and provenance, answer order, teacher profiles, initial rule versions, scenario flags, seeds, software and schema versions, and model and prompt versions and generation settings. Keep private artifacts separate and restricted. For real data, follow the approved retention policy rather than making unrestricted copies.
- **Case history log:** record validated grades and structured failure events for replay, along with comparison routes, dialogue turns, rule proposals and reviews, and final decisions. Record case and event IDs, relevant versions, processing time, model input/output tokens, and energy only where measured or estimated with a documented method. Report run wall time and teacher wait separately from component processing. Missing compute measurements are unknown, not zero.
- **Post-run results:** the evaluator exports per-case and per-component metrics and a run summary. Save snapshots of the assistant's inferred rules by version, and keep private simulator state and injected events separate. Record allowed inputs or versioned references and concise rubric evidence, not personal data or private model reasoning in shared logs.
- **Documentation:** accompany the implementation with a data dictionary, the graph and component contracts, a quickstart for one reproducible run, a guide to adding a component, and definitions for metrics and trace fields.

| Research question | Initial measurement |
| --- | --- |
| Is grading accurate and consistent? | Compare the assistant's initial predictions separately to teacher-authorized grades and to independent reference grades or known clean simulation grades. Report mean absolute error, unresolved-case rate, and score differences on equivalent answers under the same rule version. |
| Are subjective rules being learned? | In simulation, compare inferred rule snapshots with private truth after each case, aligned by scope and effective version. Track rule precision/recall, numeric parameter error, and cases to recover after a change. |
| Are mistakes or drift caught without overreacting? | Match alerts to known scenario events. Report false positives and detection delays separately for isolated noise, drift, and explicit rule changes. |
| Can the audit detect simulated bias? | Compare matched answers across synthetic groups. Report disparity size and uncertainty, sample sizes, and false alerts in control runs without injected bias. |
| What does collaboration cost? | Track teacher overrides and corrections, dialogue turns, elapsed and processing time, token use, and measured or explicitly estimated energy. |

Compare teacher-only grading, a rubric-only assistant, and an adaptive assistant using the same exogenous scenarios and repeated seeds. Reserve unseen answers for evaluation; specify whether the assistant is frozen or learning online, and record each initial prediction before revealing that case's teacher grade. Treat agreement with a teacher as a collaboration measure, not proof that the grade is correct.

## Plan

Follow the [numbered implementation sequence](PLAN.md#12-implementation-sequence-and-completion-gates) and record test evidence in the [implementation tracker](TODO.md). The first fixture has two questions, a shared rule, one question-specific rule, and two teachers who differ on a known scoring preference.

**Baseline exit check:** Smoke-test both prompts on the synthetic exam. Then use fixed test responses or replay recorded responses to verify confirmed agreement, multi-turn disagreement with a teacher decision, and a reviewed rule update in a later prompt. A capped or timed-out case must remain ungraded pending review. Check that each transition is traceable and that the assistant-facing trace contains no private simulator data.

### Research extensions

- **LLM-assisted rule inference or dialogue, one at a time.** Keep the simple prompted graders as the baseline. If adding a model call for rule inference or dialogue, test its structured responses and failures with a stub, then compare against the baseline on the same fixtures. Add a judge only if its checks measurably improve results.
- **Weighted criteria.** Test inheritance, deductions, bounds, and aggregation before enabling criteria for one question and connecting them to the grader and comparator. Confirm that total-only runs behave as before.
- **Simulator perturbations.** Add noise, conditional drift, and explicit rule changes in separate passes. For each, test the seeded trigger and expected score or rule change, then run one isolated scenario before combining modes.
- **Optional bias research.** Add the synthetic bias injector and verify the expected disparity on matched answers before connecting an offline detector. Keep audit metadata outside the grading and rule-learning model inputs.
- **Human pilot.** After protocol approval, connect a real teacher at the existing wait point. Test preview, confirmation, override, resume, and access controls before using study data. Consider calibrated confidence to prioritize review; do not remove teacher approval without a separately evaluated protocol.

## TODOs and open decisions

Track dataset choice, grading controls, simulator profiles, data handling, and provider and measurement decisions in [open decisions](TODO.md#open-decisions).
