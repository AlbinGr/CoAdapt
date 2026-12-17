# Architecture and grading workflow

The end system uses a small, locally served open-weight LLM grader, versioned grading instructions, and teacher-confirmed cases. The assistant proposes a score, cites evidence, and checks contradictions against precedent. Teacher decisions can improve the assistant's instructions without changing model weights, and the assistant can give the teacher grounds to reconsider a decision. The [project description](../project_description.pdf) specifies the research method and scope. The [build order](../PLAN.md#build-order) starts with prompt materials and introduces each component as needed.

## Responsibilities

| Component | Owns |
| --- | --- |
| Data intake and review | Linked exam, exercise, and answer records, plus provenance. Review source materials and freeze the version used by a run. [Data schema](data-schema-v1.md) |
| Prompt library and grader | Compose the official global and exercise materials, applicable inferred rules, retrieved examples, and one answer. Validate the structured score, rationale, and citations. [Prompt library](prompt-library.md) |
| Teacher adapter | Supply an independent opening grade and respond to suggestions or questions. Start with a simulated teacher and scripted actions. The same interaction contract can support a human teacher in follow-on work. |
| Case workflow | Collect opening grades, route visible dialogue, track unresolved cases, and record teacher-authorized final grades and rule decisions. |
| Instruction and case memory | Store versioned inferred rules, teacher-confirmed cases, and their history. Retrieve cases by rubric criteria, test proposed edits by replay, and show affected grades to the teacher. |
| Benchmark and evaluator | Configure matched streams and runs. Compute metrics from archived decisions and authorized reference data after scoring is complete. [Evaluation plan](evaluation.md) |

```mermaid
flowchart LR
    INPUT["One answer and official grading materials"] --> ASSISTANT["Assistant grader"]
    INPUT --> TEACHER["Teacher adapter"]
    STANDARD["Active instructions and confirmed cases"] --> ASSISTANT
    PRIVATE["Private simulator profile and events"] --> TEACHER
    ASSISTANT --> WORKFLOW["Case workflow"]
    TEACHER <-->|Visible grades and dialogue| WORKFLOW
    WORKFLOW --> HISTORY["Case history and teacher decisions"]
    HISTORY --> REVIEW["Rule proposal and replay"]
    REVIEW -->|Reviewed version| STANDARD
    HISTORY --> EVALUATION["Post-run evaluation"]
    PRIVATE -->|Authorized reference data| EVALUATION
```

See the [diagram gallery](diagrams/README.md) for the individual grading, authoring, and evaluation flows.

## Information boundaries

| View | Inputs |
| --- | --- |
| Shared grading input | Applicable public exam and exercise materials and one student answer, projected from `LearnerInput`. |
| Assistant | Shared grading input, active reviewed inferred rules, comparable confirmed cases, and visible teacher feedback. The opening prediction uses the pinned rule version before score exchange. |
| Simulator | Shared grading input and its private profile and scenario schedule. Its public response contains the visible score, comment, or action. Intended scores, private rules, and event labels stay in restricted records. |
| Evaluator | Frozen case history, rule versions, telemetry, and authorized restricted references. Joins happen after the run. |

Keep restricted data outside assistant prompts, memory, checkpoints, caches, and trace payloads. Record the assistant's opening suggestion, teacher's opening grade, and teacher-authorized final grade as distinct events. The workflow retains unresolved cases in the history and uses confirmed cases as precedent.

## Case workflow

1. **Open and score.** Pin the answer, official rubric, prompt versions, and active inferred instructions. Record both opening scores before either is revealed. For each model grader, validate the output against the question's score bounds and the IDs supplied to that grader.
2. **Compare and discuss.** On agreement, ask for confirmation. On disagreement, show the answer evidence and, when available, comparable confirmed cases. Criterion profiles record which requirements are met, partially met, or missing. They support checks for unequal scores on equivalent answers and lower scores on answers that do at least as well on every criterion. At cold start, seed the grader with the official rubric and select early cases that cover varied criterion profiles.
3. **Resolve the case.** The teacher may confirm, accept, override, or clarify. Relevant explanations include a mistaken grade, a scoped exception, a changed standard, and an earlier grade that should be reviewed. A single disagreement can justify a question. Stronger evidence comes from explicit rules, comparable precedent, repeated contradictions, or teacher clarification. Invalid output, a timeout, or a turn limit can leave the case unresolved and visible for follow-up.
4. **Review a rule edit.** Propose the smallest supported change with an explicit scope and case evidence. Replay candidate instructions on the active confirmed cases before activation. Present affected grades for review. Record the rule decision separately, preserve historical versions, and require a separate teacher decision for any historical regrade.

## LangChain tasks and provider integration

Start with the prompt templates and fixture review. The static grader then makes one structured call per answer through the configured [inference gateway](inference.md). Pin the model and prompt versions and record validation failures. Grading, input projection, and evaluation can run without a workflow engine.

Introduce LangGraph when cases need stateful dialogue and resumption. Keep grade authorization and rule activation in application services. Use stable operation IDs so a resumed step can recover an earlier commit without duplicating a decision. Keep checkpoints for execution progress and durable domain records for decisions and rule history. See the [framework decision](decisions/0001-framework-and-evaluation.md).

## Local workbench

Review prompt examples and authored materials directly in versioned files for the first milestone. A later interface can call the same services as a command-line tool to review drafts or present teacher actions. Only reviewed materials enter a grading run.
