# Component architecture

Status: proposed architecture. [MY_STRUCTURE.md](MY_STRUCTURE.md) defines the grading baseline. [PLAN.md](PLAN.md#12-implementation-sequence-and-completion-gates) expands it into build, test, and integration steps. This document maps the components and the information exchanged between them.

The first application is total-score grading on a small synthetic exam. The assistant and the simulator each use a simple prompted LLM with validated structured output. Teacher dialogue starts scripted; the teacher can later be a real person using the same interaction contract. The teacher decides the final grade. Other judgment tasks can supply their own decision schema and domain adapter later.

The four diagrams are rendered SVGs with editable Mermaid sources. Open an image directly to zoom.

## 1. Project components and their roles

![Component architecture: approved inputs, two independent graders, visible dialogue, and a separate case history log](docs/diagrams/01-modules.svg)

[Open full-size](docs/diagrams/01-modules.svg) | [Mermaid source](docs/diagrams/01-modules.mmd)

| Component | Role in the project | Main information exchanged |
| --- | --- | --- |
| Intake and local workbench | Import or author exam material; review LLM drafts before publication | Validated exam, questions, answers, and official rubric; approved private simulator resources are separate |
| AI assistant | Suggest a grade, compare opening scores, discuss differences, and propose rule changes | Independent suggestion and evidence; its own scoped, versioned inferred rules |
| Teacher adapter | Produce an opening grade and respond to suggestions. The simulator uses private rules; a human can enter the grade instead. | Visible grade, rationale, questions, clarification, and teacher decision; never private rule IDs or event labels |
| Case history log | Record what happened in a run without overwriting events | Predictions, dialogue, final grade, and rule-version references. Case memory reads permitted finalized cases. |
| LangGraph and structured inference | Route messages and checkpoints; invoke scoped grade and authoring tasks | Typed requests/responses and trace references, not direct access to either component's rule store |
| Experiment runner and post-run evaluator | Run comparable conditions; separately measure outcomes from completed records | Pinned inputs and seeds, private reference exports, metrics and reports |

LangGraph records both opening scores before either is shared. Only visible suggestions and teacher observations are exchanged. The assistant owns its inferred rules; the case history log is neither that rule set nor a copy of the simulator's private data.

## 2. Learning and collaboration workflow

![LangGraph workflow: independent opening grades, bounded teacher dialogue, final decision and separate rule review](docs/diagrams/02-workflow.svg)

[Open full-size](docs/diagrams/02-workflow.svg) | [Mermaid source](docs/diagrams/02-workflow.mmd)

**LangGraph coordinates the workflow.** It carries typed state, routes each case, and checkpoints at teacher interactions. The initial workflow is explicit; only the grading calls need an LLM. Later diagnosis or full replay can be tested as replaceable subgraphs.

| Capability | Responsibility | Result |
| --- | --- | --- |
| Open the case | Pin versions and obtain independent grades | Validated `total`, brief `rationale`, and cited `rule_ids` from each model call |
| Compare and discuss | Route exact/near agreement to confirmation; present evidence for disagreement and allow bounded follow-ups | Teacher confirmation, acceptance, override, clarification, or unresolved case |
| Finalize the grade | Validate the teacher action and append the decision once | Teacher-authorized grade, or no final grade if unresolved |
| Review a rule candidate | Propose an evidence-backed patch, check conflicts, and preview affected cases | Separate teacher approval to activate a new inferred rule version for later cases |

No silent regrading: earlier grades keep their rule versions, and a grade revision requires its own authorization. Full case replay and conflict resolution are a later, stricter research gate. Pending cases remain visible in evaluation but do not become precedent.

Framework integration and recovery details are in [docs/workflows.md](docs/workflows.md). The diagram shows business capabilities; node boundaries can be finer where checkpointing, failures, or independent replacement require them.

## 3. Authoring and shared model access

![Local authoring and inference: generate a scoped draft, revise it with feedback, and export only approved inputs](docs/diagrams/03-services.svg)

[Open full-size](docs/diagrams/03-services.svg) | [Mermaid source](docs/diagrams/03-services.mmd)

**The local workbench reviews inputs; it is not the grading engine.** Import or create one question, choose whether the rule is official or private to the simulator, then ask for a structured draft. Edit, reject, request a revision with feedback, or approve it. Record the draft and decision; only a validated, versioned approval is exported. Inferred rules are reviewed separately during grading. See [the authoring plan](PLAN.md#71-local-authoring-and-hitl-approval).

**LangChain supplies model integration.** The grading and draft tasks use the same gateway with separate roles, resource scopes, and traces. Each baseline grader makes one call and validates the result; failure leaves the case ungraded for review, with no silent fallback. The workflow can run from the CLI without the workbench.

| Concern | Independently configurable role |
| --- | --- |
| Model identity | Family, immutable weights/tokenizer revisions, context constraints |
| Inference backend | BFH/local serving endpoint, protocol, authentication reference, capabilities, limits |
| Generation policy | Sampling, output budget, repeated-sample policy |
| Role binding | Which model/backend/policy the assistant grader, simulator grader, or draft task uses. Active evaluation, if added, has its own scope. |
| Versioned inputs | The approved dataset owns the official rubric. `instructions/prompts/runtime/` holds model templates. Private teacher profiles and evaluation labels live outside the repo. |
| Observability | Always-on token/time/resource/energy records, errors, coverage, archive completeness |

Shared infrastructure does not grant access to another component's private data. Keep assistant, simulator, and authoring artifacts in their own visibility scopes. All model calls go through the tracked gateway.

Token counts come from reported usage or a pinned-tokenizer estimate. CodeCarbon records energy/emissions estimates. Server and client coverage are distinguished; unavailable measurements remain explicit. These requirements apply across all domains and workflows.

## 4. Independent evaluation and experiment flow

![Post-run evaluation: case history and restricted simulator references meet only after grading to produce metrics and reports](docs/diagrams/04-experiments.svg)

[Open full-size](docs/diagrams/04-experiments.svg) | [Mermaid source](docs/diagrams/04-experiments.mmd)

**The post-run evaluator is a separate research analysis component, not a grader.** It reads the case history and joins restricted simulator references by run and case ID, for example to measure whether a known half-point error was flagged. It can also evaluate a real-teacher run with available references. It does not execute live grading, change grades, or return truth labels to the assistant.

| Evaluation dimension | What it establishes |
| --- | --- |
| Alignment | Agreement between decisions and authorized references, using metrics compatible with the decision schema |
| Personalization | Whether frozen learned instructions transfer to held-out items better than official or another supervisor's instructions |
| Error and change handling | Detection/handling of mistakes, hidden criteria, and genuine changes; false alarms, contamination, adaptation delay |
| Workload | Confirmations, corrections, questions, replay reviews, effort sensitivity, break-even against manual work |
| Robustness and component quality | Profile/evidence accuracy, invariances, instruction retention, compactness/stability, failure modes |
| Efficiency | Tokens, latency, compute resources, energy/emissions coverage, and known financial cost |

Start with teacher-only, rubric-only assistant, and adaptive assistant under comparable conditions. Metric plugins operate on immutable records. A later protocol needing fresh held-out predictions uses its own frozen model/rule snapshot and inference scope.

For C1/personalization, evaluation freezes the learned instructions and model settings, with retrieval and supervisor interaction excluded. Optional LLM judges use explicitly versioned tasks and never replace controlled simulator truth. Missing references yield a documented unavailable metric; they do not remove an item from the study or become a zero score.

Simulator intended decisions, hidden standards, and event labels reach only authorized evaluation inputs. The online assistant sees visible supervisor feedback. A real-supervisor study can supply human reference annotations for applicable metrics; metrics needing unavailable simulator truth remain unavailable.

The evaluation contracts, plugin structure, and independence checks are described in [docs/evaluation.md](docs/evaluation.md).

## 5. Adapting the project

| Desired change | Replace or configure | Retain |
| --- | --- | --- |
| New dataset or topic | Source manifest and a small adapter if needed; start with the same exam, question, and answer records | Workflow, model access, and run history |
| New workflow behavior | Explicit LangGraph factory or a replaceable function in the owning module | The other components and typed contracts |
| New LLM or hosting service | Model/backend/generation/role configuration, integration adapter when needed | Domain and learning workflow |
| New teacher behavior | Human workbench view or isolated simulator policy | The assistant and typed opening-grade, dialogue, and approval contracts |
| New evaluation question | Metric/protocol plugins, authorized references, suite configuration | Run archives, common evaluation API, comparison framework |
| New experiment condition | Frozen experiment/domain/workflow/simulator/evaluation references | Method interfaces and evaluation components |

Keep the first version grading-specific rather than implementing several hypothetical domains. Keep grading semantics out of the workflow, UI, and runtime adapters so a different task can supply its own policy later.

### Repository ownership

Use one `coadapt` package with shallow modules. See the [repository tree](PLAN.md#start-with-one-package) and [dataset layout](PLAN.md#data-and-dataset-layout) for where to make edits.

| Module | Owns |
| --- | --- |
| `contracts.py`, `grading.py` | Validated records, scope and score checks, shared grade task |
| `datasets.py`, `authoring.py` | Source import, drafts, approval, and immutable JSON/JSONL snapshots |
| `assistant/`, `simulator/` | Inferred rules and case memory on one side; private rules and prompted teacher on the other |
| `workflow.py`, `experiments.py` | LangGraph case routing; separate run setup and scheduling |
| `inference.py`, `runs.py` | Scoped model access; separate manifests, append-only events, and replay |
| `evaluation/` | Post-run metrics and reports from authorized records |
| `cli.py`, `workbench.py` | Thin entry points sharing the same headless functions |

The workflow and assistant receive an injected teacher interface; they do not import the simulator or its state. The evaluator reads authorized archives without importing live grading or mutating learner state.

## 6. Documentation and diagram maintenance

Keep component roles, data schemas, visibility boundaries, graphs, and reproduction instructions current with implementation. Use uv for Python dependencies and execution. Preserve detailed run records.

Edit the linked Mermaid sources and regenerate SVGs with [docs/diagrams/render.ps1](docs/diagrams/render.ps1). The helper uses pinned Mermaid CLI and an installed Chrome/Edge browser; its optional PreviewDirectory parameter also creates PNG previews for visual checks.

These documents describe the implementation target. See the [tracker](TODO.md) for progress and the [versioned user guides](../docs/README.md) for available functionality.
