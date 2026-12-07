# Repository plan: Human-AI Co-Adaptation

Revision: 2  
Status: proposed architecture and implementation plan. Current progress is recorded in [TODO.md](TODO.md), and available operations are documented in the [versioned user guides](../docs/README.md).

Baseline architecture: [MY_STRUCTURE.md](MY_STRUCTURE.md). Research claims and work-package commitments come from [project_description.pdf](project_description.pdf), particularly B.3 (scope), B.4 (evaluation), B.5 (work packages), and B.7 (open science). The [implementation sequence](#12-implementation-sequence-and-completion-gates) expands the baseline into steps with test and integration gates.

Component-level views: [STRUCTURE.md](STRUCTURE.md). Framework integration: [docs/workflows.md](docs/workflows.md). Independent evaluation component: [docs/evaluation.md](docs/evaluation.md).

## 1. Purpose and scope

Build a research system that learns a teacher's subjective grading rules as readable, versioned instructions. The assistant proposes grades and flags possible inconsistencies; the teacher authorizes each final grade. Grade approval, inferred-rule approval, and revision of old grades are distinct actions. The research method adds structured discrepancy diagnosis and full case replay after the first working loop.

The repository must support the proposal's two claims:

- **C1: personalisation.** An LLM using the learned instructions alone reproduces the supervisor's intended judgments better than the official rubric or another supervisor's instructions.
- **C2: error and drift handling.** Checking feedback against precedent improves detection and handling of mistakes, hidden criteria, and changes of standard, without increasing workload beyond manual grading.

First slice: one synthetic two-question exam, two simulated teacher profiles, total scores only, and one simple prompted LLM call per grader with validated structured output. Use scripted teacher dialogue, not a scripted grader. Build a small local authoring workbench to draft and approve an exam input; keep the run headless-capable.

Then add public English short-answer data, controlled simulator perturbations, the rule-based research control, and independent-family comparisons on BFH infrastructure. A real-teacher adapter can replace the simulator for a pilot after protocol approval; keep simulation for controlled studies. Keep German SAF replication behind the proposal's D3.1 schedule gate. Essays, shared standards, specialised grading models as a system feature, and autonomous grading belong to follow-on work. The periodically fine-tuned encoder **baseline** remains part of the planned evaluation.

### Mandatory engineering requirements

- Use **uv for all Python dependency management and execution** in development, CI, notebooks, deployment, and experiment reproduction. Commit the lockfile and record its identity in every run.
- Use **LangGraph for stateful workflow orchestration and LangChain for model/tool integration**. Keep domain rules and metric calculations behind typed contracts, so graph nodes and task implementations remain independently replaceable.
- Instrument **every run and experiment** from startup: tokens, timing, resource use, energy/emissions tracking, errors, and provenance. Instrumentation is part of the execution path, not an optional analysis script.
- Keep the **assistant, simulator, post-run evaluator, and experiment runner in separate modules under one Python package**, connected through typed inputs and outputs. A module boundary alone does not grant or enforce data access; restrict what each module can load.
- Keep **grading policies separate from orchestration and infrastructure**. Implement grading first; extract a generic domain adapter when there is a second concrete use.
- Keep **one editable home for each input**: dataset sources and official rubrics, prompt templates, and restricted simulator/evaluation resources. Pin approved inputs by version and hash in each run.
- Keep **complete documentation and structured execution records** current with implementation. A result is complete only when its configuration, resource versions, decisions, outputs, telemetry, and reproduction instructions are available.

## 2. Architecture decisions

| Decision | Reason |
| --- | --- |
| One `coadapt` package with a shallow, component-oriented layout | A reader can find data intake, grading, simulation, and evaluation directly without navigating layers of wrappers or installing separate packages. |
| A modular monolith with explicit interfaces | Modules can be tested and replaced independently; separate deployments can be introduced if operational needs justify them. |
| LangGraph Graph API for orchestration | Compose stateful nodes/subgraphs, conditional transitions, durable checkpoints, and supervisor interrupts through an established runtime. |
| LangChain for AI task integration | Reuse model, message, prompt, structured-output, tool, and callback interfaces through the project's configured inference gateway. |
| Framework-independent domain models and business stages | Grading, diagnosis, metrics, and rule lifecycle remain testable through contracts while LangGraph owns runtime coordination. |
| Independent evaluation module | Run metrics on a saved archive without importing the simulator or starting the grader. |
| One shared inference gateway, injected into consumers | Every LLM-consuming component uses the same configuration, validation, tracing, and caching path. |
| Named backend, model, generation, and role settings in one file initially | Change one concern without navigating a directory of one-file config categories. Pass only the resolved settings needed by each component. |
| Sequential processing within a supervisor stream | A decision at step t must only use information available by t. Independent streams and replay calls can run concurrently. |
| Versioned state with an append-only audit history | Decisions, instruction edits, standard changes, and pending conflicts must be reconstructable. |
| Mandatory telemetry and experiment records | Compare methods on scientific performance, tokens, runtime, resources, and energy with clear measurement provenance. |
| Versioned dataset snapshots and prompt files | Find the editable source once; a recorded run still resolves the exact approved content it used. |
| Headless application services and a thin local workbench | Use the same authoring, review, and run services from the CLI and the UI. Add authoring early; add real-teacher review after pause/resume is tested. |

Use a `src/` layout so imports exercise the installed package; see the [Python Packaging User Guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/). `uv` is the required dependency manager, with `pyproject.toml`, a committed `uv.lock`, and a pinned `.python-version`. Add/remove dependencies with `uv add`/`uv remove`; update the lock intentionally with `uv lock`. Use `uv sync --locked` for setup and CI and `uv run --locked ...` for project commands. These modes reject an outdated lockfile instead of silently updating it; see the [uv locking documentation](https://docs.astral.sh/uv/concepts/projects/sync/). Do not maintain a parallel pip/Poetry/Conda dependency workflow. Create notebook environments through uv and record any optional extras/groups used.

At implementation start, resolve and lock compatible `langgraph`, `langchain`, provider-integration, and persistent-checkpointer packages with uv. Record their versions in run manifests and test upgrades against saved graph state. Use local framework execution and local telemetry by default; adopting LangGraph/LangChain does not require hosted LangSmith tracing. The [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) and [LangChain model guide](https://docs.langchain.com/oss/python/langchain/models) describe the framework roles adopted here.

## 3. Proposed repository structure

### Start with one package

```text
.
|-- AGENTS.md                  # Codex entry point
|-- .agents/skills/            # Repository-specific Codex skills
|-- docs/
|   |-- README.md              # User documentation and version index
|   `-- <version>/README.md    # Tested setup and usage at each published documentation version
|-- instructions/
|   |-- README.md              # Planning and implementation entry point
|   |-- instruction.md         # Repository-wide engineering instructions
|   |-- MY_STRUCTURE.md        # Research architecture and baseline
|   |-- PLAN.md                # Build sequence and acceptance checks
|   |-- TODO.md                # Live implementation status and decisions
|   |-- STRUCTURE.md           # Component diagrams
|   |-- LLM_INFERENCE.md       # Shared provider and client design
|   |-- docs/                  # Workflow and evaluation specifications
|   `-- prompts/
|       |-- <component>/vN.md  # Versioned implementation briefs
|       `-- runtime/           # Versioned runtime templates, added with model tasks
|-- pyproject.toml             # One uv project
|-- .python-version
|-- uv.lock
|-- configs/
|   |-- inference.yaml         # Backends, models, generation and role bindings
|   `-- experiments/          # One file per experiment; start with smoke.yaml
|-- datasets/                  # Source manifests and small synthetic inputs
|-- src/coadapt/
|   |-- contracts.py           # Validated records and small cross-component interfaces
|   |-- datasets.py            # Import, validate, split and load approved snapshots
|   |-- authoring.py           # Draft, revise, approve and publish inputs
|   |-- grading.py             # Rule resolution and shared structured grading task
|   |-- assistant/             # Comparator, permitted case memory, inferred-rule changes
|   |-- simulator/             # Prompted teacher, scripted dialogue and private state
|   |-- workflow.py           # LangGraph case flow, interrupts and guarded commits
|   |-- inference.py          # LangChain provider calls, timeouts and usage capture
|   |-- runs.py                # Manifest, case history, telemetry and replay
|   |-- evaluation/           # Read-only post-run metrics and reports
|   |-- experiments.py         # Wire components and schedule runs
|   |-- cli.py                 # Headless entry points
|   `-- workbench.py           # Local authoring UI; real-teacher view later
`-- tests/
    `-- fixtures/              # Fixed model responses and isolated simulator test data
```

The tree shows where to start, not files to create on day one. Keep one file per small concern. Split it when there is a concrete second implementation (for example, a second dataset importer) or an independently testable concern. Name tests after the component they cover. Do not start with plugin registries, an extra wrapper for every action, or a duplicate implementation in the UI.

| If I want to change... | I go to... |
| --- | --- |
| A question, reference answer, or official rubric | The source `exam.json` or a workbench draft, then approve a new snapshot |
| The instructions sent to the grading LLM | The template under `instructions/prompts/runtime/` and score validation in `grading.py` |
| How a simulated teacher replies | `simulator/` and its private profile, not `workflow.py` |
| How the assistant learns a preference | `assistant/`; use approved visible feedback, not simulator truth |
| A workflow decision or wait point | `workflow.py`; keep data access, model calls, and metrics in their owning modules |
| Which dataset, teacher mode, and model a run uses | The experiment config and `inference.yaml`; create a new run instead of editing the old manifest |

### Dependency and visibility rules

- `contracts.py` has no imports from LangGraph, LangChain, the UI, or runtime modules. Use it for validation and interfaces shared by two actual components.
- `experiments.py` wires a workflow to injected graders, repositories, and a teacher adapter. `workflow.py` and `assistant/` do not import the simulator, runner, UI, or evaluator. They receive only the teacher's visible score, comments, and actions. The human adapter uses the same requests.
- `simulator/` owns its private rules, policy, and truth. It can reuse `grading.py` and scoped inference, not assistant internals. `evaluation/` reads authorized immutable records and does not import live grading or scheduling code. Only post-run evaluation joins private truth with the assistant's records.
- The CLI and workbench call the same headless functions. Neither writes active rules or grades directly. Create clients and open stores explicitly at startup; choose resource scopes before loading anything. In CI, test both dependency direction and what reaches prompts, caches, events, and checkpoints.

### Data and dataset layout

Keep dataset inputs, private research data, and run outputs separate. Under `datasets/<dataset_id>/` in the repo, keep one `source.json` describing the import. Commit only source payloads that are safe to share. The [synthetic proofs example](../datasets/synthetic_proofs/source.json) includes [the exam](../datasets/synthetic_proofs/exam.json) and [five authored answers](../datasets/synthetic_proofs/answers.jsonl) for development. Import and approve a snapshot before running the workflow. For an external dataset, the repo source manifest records the upstream revision, licence/access requirements, and checksums. Any licensed or restricted payload stays local.

Use a configurable local data root (`COADAPT_HOME`), outside the repo and live OneDrive synchronization:

```text
<data-root>/
|-- raw/<dataset_id>/<source_revision>/    # Unchanged restricted downloads or supplied files
|-- drafts/                               # Unapproved imports and workbench review history
|-- datasets/<dataset_id>/<version>/       # Approved, immutable grading snapshots
|-- runs/<run_id>/                         # Case history, run manifest and permitted outputs
`-- restricted/
    |-- simulator/                        # Teacher profiles and scenario inputs
    |-- evaluation/                       # Reference grades and optional audit metadata
    `-- runs/<run_id>/                     # Private simulator traces and event labels
```

Use the same grading snapshot format for a UI-created exam and an external dataset. Start with one global task per snapshot in three UTF-8 files. SQLite is for draft review, case events, and checkpoints, not the only copy of a published snapshot.

| File in an approved snapshot | Contents |
| --- | --- |
| `manifest.json` | Dataset ID and version, schema version, source/adapter revision and checksums, licence and access scope, file hashes, split policy and seed where applicable, approval and lineage references. A repo `source.json` documents where to import from; it is not an approval. |
| `exam.json` | `GlobalTask` with `task_id`, instructions and official shared rules; `questions` with `question_id`, prompt, optional reference answer, `max_score` and official question rules. A rule has a stable `rule_id`, `target_key`, text and optional typed parameters. Nesting defines global or question scope. |
| `answers.jsonl` | One `Answer` per line with `answer_id`, `question_id`, `text`, and `split` (`development` or `held_out` initially). Use opaque source references and parent-answer IDs for provenance where applicable; omit them and split tags from grading prompts. |

**Import, review, publish.** An importer maps one source into this shape; the workbench uses the same validation for authored data. Check uniqueness and references, legal point scales and rule scopes, and required fields. Generate missing values only as drafts. Approve an immutable version with file hashes; corrections produce a new version, not edits to an approved file. Resolve an experiment's `(dataset_id, version, manifest hash, split)` before grading. Preserve stable item IDs across compatible revisions; `dataset_id`, version, and `answer_id` identify the exact answer used in a case.

Keep **official reference answers** (rubric context) distinct from **reference grades** (evaluation labels). Never copy source grades, learner identifiers, protected attributes, or simulator truth into the grading snapshot. Grade references and optional audit metadata live under `restricted/evaluation/`, keyed by dataset ID, version, and answer ID. Keep original answers and derived variants in the same split; group answers by learner before dropping source identities if the study requires learner-level separation. Only allowed development data can supply prompt examples or learning cases for a held-out test. Do not treat generated synthetic data as authentic pupil records.

## 4. Shared LLM access

[LLM inference provider plan](LLM_INFERENCE.md) specifies the MLMP and local backends, credential handling, and client interfaces.

### 4.1 One inference configuration, four named sections

| Concern | Contains | Excludes |
| --- | --- | --- |
| Backend | Adapter/protocol, base URL, authentication variable, timeouts, concurrency, supported features | Task prompts and teacher rules |
| Model | Model ID, family, weights/tokenizer revision, declared context limits | Endpoint credentials and task assignment |
| Generation | Temperature, top-p, maximum output tokens, sampling policy | Model identity and prompts |
| Binding | Logical role, backend reference, model reference, served model name, generation reference | Research algorithm logic |

The first roles are `grader` (assistant), `teacher` (simulator), and a scoped `rule_drafter` (workbench). `rule_drafter` proposes inputs for human review, not runtime inferred rules. Start with one approved backend and model if available; the assistant and teacher still have separate role registries, inputs, and traces. Add profiling, rule editing, embeddings, judges, and independent model families only for methods or studies that require them.

The serving engine is a backend choice; it is not the model. Two backends may expose different models through the same OpenAI-compatible protocol. Verify the BFH service's actual supported features before enabling an adapter capability. The `langchain_chat` adapter constructs the configured LangChain integration against the BFH endpoint; it does not imply use of an external API. Keep provider model objects and option translation inside that adapter.

Start with `configs/inference.yaml`. Profile names let an experiment change one model or sampling policy without duplicating endpoint settings. Keep private teacher rules in the restricted profile, not in this file. Resolve only the requested role and its resources for each component.

```yaml
# Proposed configs/inference.yaml; values marked ${...} are supplied by the environment.
backends:
  bfh:
    protocol: openai_compatible
    base_url: ${BFH_LLM_BASE_URL}
    api_key_env: BFH_LLM_API_KEY
    timeout_seconds: 120
    structured_output: false  # Enable only after verifying the endpoint.
models:
  primary:
    served_model_name: ${GRADER_SERVED_MODEL_NAME}
    family: ${GRADER_MODEL_FAMILY}
    weights_revision: ${GRADER_WEIGHTS_REVISION}
    tokenizer_id: ${GRADER_TOKENIZER_ID}
    tokenizer_revision: ${GRADER_TOKENIZER_REVISION}
    chat_template_revision: ${GRADER_CHAT_TEMPLATE_REVISION}
    context_window: ${GRADER_CONTEXT_WINDOW}
generation:
  baseline:
    temperature: 0.0
    max_output_tokens: 1024
roles:
  grader: { scope: assistant, backend: bfh, model: primary, generation: baseline }
  teacher: { scope: simulator, backend: bfh, model: primary, generation: baseline }
  rule_drafter: { scope: authoring, backend: bfh, model: primary, generation: baseline }
```

Reject missing references and a request for a role outside the component's scope. Independent-family studies can bind `teacher` to another pinned model on the same endpoint or another configured backend. Repeated samples use distinct sample IDs. Temperature zero is not a guarantee of reproducibility.

Each experiment file selects an approved dataset version and split, teacher mode and profile reference, method, prompt versions, and seed. Defaults live in the settings model; apply the experiment's overrides and save the resolved configuration with secrets redacted. Keep private simulator settings in their own store. Do not copy rubrics, answer lists, or private profiles into experiment YAML.

Research mode permits only explicitly configured BFH/local endpoints and disables fallback to external services. Verify the served model identity/revision against deployment metadata; fail confirmatory runs if the model cannot be identified. Reject grader/teacher family overlap for the independent-family condition, including when swapping graders in model comparisons.

### 4.2 Shared interfaces

Start with one typed generation interface, injected into the grading and authoring functions. Type hints alone do not validate a model response; validate it at the boundary. Add an embedding interface only if a retrieval method calls it.

```python
class InferenceGateway(Protocol):
    async def generate(self, request: GenerationRequest) -> GenerationResult: ...
```

`GenerationRequest` includes the logical role, messages, output schema, prompt/input resource IDs and content hashes, experiment/run/stream/step/span IDs, visibility namespace, and sample ID. `GenerationResult` includes validated output, raw response reference, effective backend/model/generation identity, input/output token counts with their source, timing breakdown, cache status, and normalized errors. Keep embedding dimensions, input tokens, and model identity in embedding results and index metadata.

Consumers call functions such as `grade_answer(...)` or `draft_rule(...)`, not a provider SDK. `grading.py` owns the grade schema and checks; `inference.py` owns LangChain integration, provider configuration, and accounting. When later methods need tools or a cache, keep them behind the same scope and usage boundaries.

### 4.3 Shared execution behavior

- Validate requested capabilities before execution. For the baseline, use native structured output if supported, otherwise request JSON and validate once in application code. A malformed response, invalid grade, or timeout leaves the case ungraded for review. No automatic repair call, second judge, or fallback model in the baseline.
- Normalize failures such as timeout, rate limit, context overflow, malformed output, and unsupported capability. Failed calls do not become grades or trigger instruction updates.
- In expanded protocols, configure bounded transport retries and semantic repair separately and log every attempt. A baseline rerun is a new, explicit attempt, not an unlogged extra call.
- Check context budgets before dispatch. Preserve the answer and active instructions; record any permitted reduction of retrieved examples. Report overflow for long-context baselines instead of silently changing their method.
- Cache exact requests using model and tokenizer revision, backend/adapter identity, complete messages, output schema, prompt version, effective generation settings, namespace, and sample ID. Rule edits and retrieval changes must produce new keys.
- Reuse a sample across methods only when the full request and sample identity match. Repeated uncertainty estimates and independent run replicates must not collapse to one cached sample.
- Keep learner and simulator caches/traces separated. Never expose teacher rules or truth through learner-facing logs or cache lookup APIs.
- Centralize concurrency, request/token budgets, and mandatory trace collection. Record every attempt before dispatch and its outcome afterward, including failures, repairs, and cache hits. Use the accounting rules in Section 8.
- Feed LangChain model/callback events into local telemetry and associate LangGraph node/interrupt/checkpoint events with the same run/span lineage. The gateway is the accounting authority; callback summaries do not add a second copy of physical usage. Framework caches/retries must use or respect the project cache and retry budget.

## 5. Domain state, persistence, and the learning loop

### 5.1 Core records

| Record | Required information |
| --- | --- |
| Work item and task specification | Domain/task/item IDs, content, public context, criterion/decision schemas, language, source provenance; grading adds question/reference answer and grade scale |
| Rule set | Separate official rubric, private simulator rules, and assistant-owned inferred rules; stable rule ID, target key, task/question scope, readable text, optional typed points, version, status and provenance |
| Input draft and review | Target namespace and item, generated or manual candidate, parent revision and source/model/prompt refs, reviewer action and feedback, approved version if any |
| Criterion profile (later) | Per-criterion status and supporting spans; criterion, extractor, prompt, and model versions |
| Grade | Validated `total`, brief `rationale`, cited `rule_ids`, rubric/rule versions and model provenance; optional criterion scores later |
| Grading case | One answer for one teacher in one run; separate assistant suggestion, teacher opening score, and teacher-authorized final grade; case status and rule-version references |
| Diagnosis | Evidence signals, candidate explanations, confidence, supporting case IDs, supervisor resolution |
| Replay result | Candidate instruction version, snapshot of tested cases, grade changes, failures, outstanding conflicts |
| Event | Ordered stream sequence, event type, actor, payload version, causal references, timestamp, workload action |

Start with the total-score grading contracts in [MY_STRUCTURE.md](MY_STRUCTURE.md#data-model-and-ingestion). Keep score bounds and rubric semantics in `grading.py`, not persistence, UI, or model adapters. Preserve native source labels in the restricted reference layer, declaring any mapping to a numeric or ordinal scale. A source grade is not a simulated teacher's intended grade. Add other decision types or dominance checks only through a defined domain policy.

Store the assistant's inferred rules separately from the **case history log**, an append-only record of case events. Case memory is a filtered read of permitted finalized cases, not a rule store. Use transactional SQLite initially, with repositories and migrations behind ports. Keep state and audit events in the same transaction; export permitted events to JSONL. Store large inference artifacts separately by content hash. Resume from committed stream positions, with idempotent decision and event IDs.

Case lifecycle distinguishes pending, active validated, quarantined, and historical/superseded records. Quarantine is explicit, reasoned, and reversible. No case or decision is silently overwritten. Scope every read and write by experiment, supervisor stream, task context, and applicable standard version.

### 5.2 Workflow and invariants

1. Pin the approved exam, answer, and rule versions. Resolve conflicting rules by target key: individual atomic > individual global > official atomic > official global; reject ambiguous ties. The assistant uses active inferred rules where the simulator uses its private individual rules.
2. Record the assistant's suggested grade and the teacher's independent opening grade before either is shared. Each baseline model grade is one structured call; the human adapter asks the teacher for the opening grade instead.
3. If both scores are valid, compare against the configured tolerance. Ask for explicit confirmation in agreement, or show evidence and request clarification in disagreement. Route invalid, timed-out, or turn-capped cases to manual review without inventing a grade.
4. Accept typed teacher actions to ask, clarify, confirm, accept, or override. Treat possible noise, drift, and rule changes as hypotheses. Commit a final grade only on a valid teacher decision.
5. From a clarification or sufficient precedent, propose a scoped add/edit/retire patch. Validate it and preview which older answers might be affected. A separate teacher decision approves activation for later cases. Keep old grades tied to their recorded versions; any regrade is a separately authorized revision.
6. In the later case-validated research method, add criterion profiles and the evidence ladder (rules, equivalents, dominance where justified, comments, persistence, and drift signals). Require complete replay of applicable cases and resolution of conflicts before activation. Incomplete replay leaves the candidate pending, not the already-authorized current grade.

Equivalence and dominance checks operate on criterion profiles for the same assessment context and compatible standard, not just text similarity. Check pairwise model comparisons in both orders. Re-extract incompatible profiles before comparing them. Versioned effective intervals allow genuine changes without forcing an old standard onto new cases or rewriting historical decisions.

Conflicts may remain pending while processing continues under a clearly recorded valid state; they must never be treated as evidence of consistency. Evaluation retains the complete original sequence and reports unresolved cases, excluded precedent, replay failures, and backlog.

### 5.3 LangGraph execution and LangChain integration

Start with one compiled `StateGraph` factory in `workflow.py`, with typed state and injected grade, comparison, and teacher functions. LangGraph owns routing and checkpoints; grading, assistant, and run services own validation and writes. Record the graph and state versions. Add another factory or a diagnosis/replay subgraph only when a second workflow needs it. See the [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api).

Keep graph state minimal: item/task and standard references, stage artifacts/status, case snapshot references, visible feedback, candidate edit/replay references, and correlation IDs. Clients, credentials, repositories, callback handlers, and private simulator/evaluation payloads are injected runtime dependencies, not serialized learner state.

Supervisor review uses a durable checkpointer, stable stream-scoped `thread_id`, `interrupt()` with a visible review request, and `Command(resume=...)` with validated feedback. The same boundary serves a person or a simulator; the harness resumes the learner with only authorized observations. Keep thread IDs distinct across experiments, methods, supervisors, and components. Resume must match the graph/state version recorded at suspension. See [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

Use persistent SQLite checkpointing initially and retain domain repositories as the authority for validated standards/cases. A graph checkpoint is execution progress, not a replacement for domain audit history. Graph replay/time travel must not silently reactivate historical standards; experimental forks get new run IDs and domain-state snapshots. See [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

Design nodes for re-entry after interruption or failure. Isolate review interrupts from irreversible effects; deduplicate request, feedback, and commit IDs. Commit domain state and audit events transactionally, then checkpoint references to the committed result. Recover a crash between those steps by looking up the same commit ID. Bound transport, graph, and semantic-repair retries under one documented budget. Do not claim exactly-once model execution or a cross-store transaction. See [LangGraph fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance).

Graph definitions preserve explicit grade and rule approval guards and the configured impact/replay gate. Baselines and ablations are separate named method variants. LangChain provides structured model calls; any later tools remain scoped. LLM-generated text cannot rewrite graph control flow, commit policies, or private-data visibility. Details are in [docs/workflows.md](docs/workflows.md).

## 6. Benchmark, simulation, and evaluation

### Data and simulation boundaries

- Prove the canonical format with a synthetic JSON importer first. Then implement ASAP-SAS and SciEntsBank adapters, with source instructions, licence conditions, checksums, preprocessing, and label mapping. Support user-supplied downloads where necessary.
- Do not redistribute source datasets. Commit small synthetic fixtures; rebuild benchmark data locally from adapters and publish permitted manifests.
- Begin with the prompted simulator grader and scripted dialogue. Add a facet/rule-based simulator as a separate exact-reference research condition, not as the first grader. A later real-teacher adapter implements the same visible opening-grade and dialogue contract. Keep private rules and reference grades out of the learner's observations, retrieval, prompts, and storage.
- Inject isolated mistakes, noisy periods, abrupt/gradual standard changes, hidden criteria, and unfamiliar answers with externally specified timing and magnitude. Support silent-teacher and ideal-feature conditions.
- Give the interaction simulator private rules for answering learner questions, but expose only the answer a supervisor would provide. Questions, confirmations, corrections, and replay review all incur workload costs.
- Freeze items, initial teacher rules, exogenous event schedules, and seeds before comparing methods. Pin sampled opening grades where the protocol needs identical observations. Preserve method-dependent dialogue and teacher adaptation rather than forcing identical outcomes.
- Calibrate difficulty on development data, then freeze teacher rules, event schedules, and evaluation settings before confirmatory runs. Prevent future answers, held-out labels, and intended grades from entering online learning.

### One method interface and common runner

Every loop variant and baseline implements `propose(item)`, `observe(feedback)`, and checkpoint/restore semantics. Interactive methods additionally request supervisor actions through the same costed interface. Baselines cannot access simulator truth. Encoder scorers implement the method interface directly; they do not need to pretend to be generative LLMs.

Start the comparison with **teacher-only**, **rubric-only assistant**, and **adaptive assistant** on the same initial conditions. Add these proposal baselines after the synthetic loop is verified:

| Group | Methods |
| --- | --- |
| Static | Official rubric alone; rubric plus graded anchors selected for score coverage or text similarity |
| Learn from every correction | Embedding case retrieval; direct criteria updates; principle compression; prompt optimisation; periodically fine-tuned encoder scorer; long-context history |
| Detection | Robust online changepoint detection; stream drift detectors; residual outlier detection; direct LLM consistency judgment |
| Reference points | Intended-grade upper bound; static grader alone; observed supervisor stream alone |

Keep encoder training and prompt-optimisation dependencies in optional package extras, while including their runs in the final evaluation matrix. Reuse frozen streams and identical requests where valid, not incompatible prompts or evidence.

Run ablations removing precedent validation, replay, questions, criterion profiles, and cold-start strategies. Compare informative versus random questions at equal workload. Add invariance checks for paraphrases and irrelevant names, formatting, or length changes if core deliverables are on schedule.

### Evaluation contracts

`coadapt.evaluation` is independent of scheduling, whether called by the experiment runner or on an existing archive. Start with a few metric functions, bundle validation, and reports. Add protocol registration when more than one study needs it. The evaluator does not own dataset acquisition, simulator generation, or learner state.

- `EvaluationBundle` contains schema-valid predictions/decisions, authorized references where available, visible interaction events, standard/profile/replay snapshots, split and domain metadata, and telemetry references. The harness exports simulator truth into this public evaluation schema without giving the evaluator simulator internals.
- `Metric.evaluate(bundle, config)` returns `MetricResult` records with name/version, value/unit, support/denominator, scope, coverage, reference provenance, and status. No missing reference or unsupported decision type is converted to zero.
- `EvaluationProtocol` composes plugins for alignment, personalization, error/drift diagnosis, workload, robustness, and efficiency. Metrics are pure functions; protocols needing held-out model calls use a separately scoped LangGraph evaluation graph and the shared inference gateway.
- The strict C1/K4 protocol freezes learned instructions and model settings, excludes retrieval and supervisor interaction, and keeps held-out items/references outside online learner state. Optional model judges use distinct versioned prompts, roles, and inference traces, and never replace controlled benchmark truth.
- Evaluation runs are tracked child runs with their own config/metric/protocol versions, input hashes, checkpoints when needed, and report lineage. Changing metrics does not rerun online learning; active prediction protocols record any new inference explicitly.
- Only this component computes canonical metrics/uncertainty and renders evaluation reports. The benchmark schedules conditions and calls it; notebooks and CLIs call the same API. See [docs/evaluation.md](docs/evaluation.md).

| Measure | Required evaluation |
| --- | --- |
| K1 alignment | Agreement with intended grades, including quadratic weighted kappa and MAE on compatible ordinal scales; report trajectories and post-change performance |
| K2 detection | F1 by event type, false alarms, and accuracy of the chosen handling action; freeze temporal event matching rules and detection windows |
| K3 workload | Costed actions relative to manual grading, including regrading after standard changes; sensitivity to action costs and break-even point |
| K4 personalisation | Held-out grading using learned instructions alone versus official rubric and another supervisor's instructions; no retrieval or supervisor input in this check |
| Secondary | Per-case inferred-rule precision/recall and numeric parameter error against aligned simulator rule versions; contamination, adaptation delay, retention, profile accuracy, token usage, runtime, energy/emissions coverage, and inference cost |

Separate development and held-out answers and teacher rule sets. Use explicit split manifests, seeded repeated runs, and uncertainty intervals that account for dependence within streams. Fix metric definitions, workload costs, and statistical comparisons before the main study. Report negative results and unresolved cases; do not improve reported performance by removing difficult answers.

## 7. Prompts and approved input references

Use one editable source for each resource. Store versioned model templates at `instructions/prompts/runtime/<task>/vN.txt`, such as `instructions/prompts/runtime/grade_answer/v1.txt`. Component implementation briefs live under `instructions/prompts/<component>/vN.md` and guide development. Keep official rubric content with the dataset and private rules with the simulator profile under the restricted store. Inferred rules belong to the assistant's versioned run state. Python and notebooks load these resources from their owning locations. See the [prompt index](prompts/README.md).

- Pin template path/version, content hash, and output schema version on each model request. The runtime contract is the schema source of truth; generate exports if needed rather than editing a second schema.
- Load only declared resources for the role. Never allow a model to choose a file path; exclude private profiles, event labels, and evaluation references from assistant resources and logs.
- Use an explicit reference to an approved development answer for a prompt example. Record the parent, transformation, and split if deriving a variant. Do not copy evaluation items into prompts.

Validate references, template variables, and permitted split/scope at run startup. Save permitted input/output snapshots or stable references in the run archive, so a change to an editable file cannot change an old run. Use directory names and manifests as the initial index; add a separate catalog only when the collection needs it.

### 7.1 Local authoring and HITL approval

Start with one local browser screen (a thin Streamlit client is one option) and the same Python services and SQLite repositories used by the headless workflow. Create or import a question, draft one rubric rule at a time, and preview the exact output that will go into the approved snapshot. The UI does not own validation, storage, or LangGraph routing.

1. Select the destination (`official` or `simulator_private`), task/question, and target requirement before generating. Supply the intended rules and score scale in the allowed scope. Runtime inferred rules belong to the assistant and are edited through the grading review flow, not this authoring screen.
2. Ask the configured LLM for a `RuleDraft` with readable text, target key, scope, and typed parameters such as `bonus_points: 0.5`. Validate identifiers, scope, numerical bounds, and conflicting targets. A model response stays a draft, even if it passes validation.
3. Let the reviewer edit, reject, request a revision with feedback, or approve. Retain the original response, reviewer change/feedback, parent draft revision, and approved hash. A revision request generates a new draft rather than replacing the old one.
4. Publish the immutable grading snapshot (`manifest.json`, `exam.json`, and `answers.jsonl`) and, separately, any approved private simulator resources. The run preparation gate rejects unresolved required fields, drafts, and cross-scope references. Once opened, the run keeps its approved input versions.

The later teacher view is a separate mode with a filtered case view. It collects the opening grade before revealing the assistant suggestion, supports the same typed actions, and never shows the simulator's truth or an evaluator's labels. A local UI does not make remote inference local; keep synthetic data first and use only approved endpoints.

## 8. Mandatory telemetry: tokens, time, resources, and energy

### 8.1 Tracking contract

Tracking applies to data preparation and workbench generation, simulator generation, learner runs, baselines, encoder training, replay, evaluation, and report generation. UI, CLI, Python APIs, and notebooks use the same tracked run context for these operations. Unit tests can inject telemetry fakes; actual experiments persist execution records.

Create a run manifest and open durable sinks **before the first operation**. Correlate every measurement with `experiment_id`, `run_id`, `attempt_id`, `worker_id`, `component`, `stream_id`, `step_id`, `span_id`, and, for inference, `request_id`/`request_attempt_id`. Use parent span IDs for hierarchy and a schema version for every record. Aggregation must support experiment -> run -> component -> task -> model -> request/attempt.

Record LangGraph graph/node/subgraph versions, thread/checkpoint IDs, interrupts/resume values, state/artifact hashes, and node attempt status. Map LangChain invocation IDs, callbacks, usage metadata, tags, and streaming outcomes onto this lineage. Record correlation metadata without placing simulator truth or credentials in inherited learner callbacks. Local sinks remain mandatory; external tracing is disabled unless explicitly configured under the institutional data policy.

| Area | Required records |
| --- | --- |
| Token usage | Input, output, total, cached-input and reasoning tokens when exposed; embedding input tokens; source of each count; tokenizer/chat-template version |
| Time | UTC start/end, monotonic elapsed seconds, queue/cache lookup/retrieval/rendering/inference/validation/retry/replay durations, simulator and evaluation time |
| Throughput | Requests/answers per second and generation tokens per second over a documented interval; time to first token only when observed |
| Compute resources | CPU time/utilization, process RSS and peak RSS, GPU/VRAM/utilization where accessible; worker hardware, OS, drivers/runtime, sampling interval |
| Energy/emissions | CPU/GPU/RAM energy estimates, total kWh, kg CO2e, measurement scope, tracker version/settings, carbon intensity source, sampling/coverage, allocation method |
| Reliability | Attempts, retries, repairs, failures, cancellations, timeouts, output validation errors, cache hits/misses, truncation, budget exhaustion |
| Financial cost | Amount, currency, price source/date and accounting basis when known; otherwise explicitly unavailable |
| Experiment state | Configuration, seeds, resource/model revisions, inputs/outputs, decisions, instruction edits, checkpoints, artifacts, completeness and termination reason |

Store each metric's unit, source, measurement scope, and quality (`measured`, `backend_reported`, `estimated`, `unavailable`, or `not_applicable`). Never encode missing values as zero. Show measurement coverage and uncertainty/limitations in summaries. Human action costs and simulated workload remain distinct from actual runtime and any observed human response time.

### 8.2 Token counting and cache accounting

Token counting is mandatory in the inference gateway, for both system and simulator calls. **CodeCarbon measures compute energy/emissions; it is not a token counter.** Use the serving backend's usage fields as the authoritative reported values, supplemented by the pinned model tokenizer and chat template for preflight and fallback counts. Keep reported and locally estimated values separate when both exist. Record the method and any discrepancy; do not estimate tokens by character count.

- Preflight must establish a valid counter for every configured model. A successful generation/embedding call must carry backend-reported counts or an explicitly labelled tokenizer estimate. If neither is possible, do not start that inference configuration.
- Count full serialized model input, including system instructions, retrieved cases, examples, tool/schema content, and chat-template overhead when available. Generated output estimates cannot recover hidden reasoning or server-only tokens; mark that coverage limitation explicitly.
- Record usage per physical attempt, including repair prompts and retries. For a failed/aborted request without server usage, retain known input/partial-output estimates and mark the rest unknown; do not assume it used zero compute.
- Separate **logical token usage** of the result served to a consumer from **new backend token usage** incurred during this execution. A local cache hit retains the source response's logical counts but adds zero new inference tokens; cache lookup still incurs time/resource costs.
- Keep original physical execution IDs on shared cached responses. Do not count reused samples as new independent samples, or charge the original physical usage to each method again in a combined experiment total.
- Distinguish the local response cache from backend prompt caching. Backend cached-input tokens are a subset of backend input usage, not an additional total. Document whether reasoning tokens are included in output totals to prevent double counting.

### 8.3 Timing and compute accounting

Use monotonic clocks for durations and UTC timestamps for joining events across hosts. Record retry backoff and queue wait separately from inference service time. Preserve wall-clock run duration and summed task durations as distinct metrics; overlapping asynchronous spans must not be summed as elapsed run time. Record sampling intervals and scope for CPU/GPU/memory statistics rather than implying continuous observation.

Instrument both the client process and inference server when server access is available. For remote BFH endpoints, join server/job measurements using propagated request/job IDs. Client-only observations do not establish GPU utilization, peak VRAM, or energy of the remote server. If server instrumentation is unavailable, mark those fields unavailable and label coverage as client-only.

### 8.4 CodeCarbon integration

Include `codecarbon` in the uv-managed runtime dependencies and initialize it through `runs.py`. Use local output and resolved compute-location settings so measurements do not require external emissions reporting. Persist raw measurements alongside normalized telemetry. See the [API reference](https://docs.codecarbon.io/latest/reference/api/) and [output reference](https://docs.codecarbon.io/latest/reference/output/).

Run energy tracking on the machine doing the work. A client tracker measures the client; a server tracker measures the inference host. Prefer one authoritative collector per allocated worker/device scope. Do not create nested per-request hardware trackers whose overlapping measurements would be double counted. Join task spans to collector intervals; label any allocation of shared energy to individual requests as an estimate with its formula and assumptions.

Record tracker mode, selected devices, sampling interval, hardware sensor/estimation method, carbon-intensity provenance, and any configured datacenter factor. GPU power is device-level even in process tracking mode, so shared-device energy must not be presented as exact per-process use; see [CodeCarbon tracking configuration](https://docs.codecarbon.io/latest/how-to/configuration/). Keep total measured/estimated energy separate from workload allocations and prevent duplicate intervals across workers.

Energy tracking is always initialized and its outcome always recorded. Unsupported hardware, unavailable server instrumentation, or tracker failures produce explicit coverage/error records. These limitations do not justify disabling token, timing, or provenance tracking. Runs lacking energy coverage cannot be used as complete energy comparisons. Never turn unavailable hardware readings into fabricated zero emissions.

### 8.5 Lifecycle, failure handling, and reports

Flush telemetry periodically and at checkpoints. Finalize and export on success, handled failure, or cancellation; recover the last durable state after a crash and mark an unfinalized attempt interrupted. Start a new linked attempt when resuming, preserving previous events. Finalization is idempotent so retries cannot duplicate totals.

If required token/time/provenance recording cannot persist, checkpoint and stop rather than continue with unrecorded decisions. Never label a run complete while required records or artifact references are missing. Reports show totals and distributions by component/model/task, actual versus cache-served usage, incomplete requests, measurement coverage, and all failure/termination reasons.

## 9. Complete experiment records, reproducibility, and scaling

An experiment describes the study/matrix; a run is one method/teacher/seed configuration; an attempt is one execution or resume segment. Give generated teacher streams their own tracked runs and link consuming runs to them. Preserve the distinction between intended configuration and the effective configuration after resolution.

Use a collision-safe `<name>_<version>_<UTC timestamp>` run ID. Store authorized run records under `COADAPT_HOME/runs/<run_id>/`, with private simulator records separately under `COADAPT_HOME/restricted/runs/<run_id>/`. Start with this layout:

```text
<run_id>/
|-- manifest.json      # Status, resolved IDs/settings, hashes, version and attempt lineage
|-- events.jsonl       # Ordered case history; opening grades, dialogue and decisions
|-- telemetry.jsonl    # Usage, time, resource coverage, failures, attempt IDs
|-- state/             # Checkpoints, recorded responses and inferred-rule snapshots
`-- reports/           # Post-run metrics and readable summary
```

The active database and checkpoint files live below `state/`; JSONL is the export, not a second editable copy. Keep inference artifacts in the corresponding visibility scope. Record the following in the manifest or its linked artifacts:

- Full CLI invocation or API/notebook entry point; redacted effective settings and overrides; code commit plus patch/digest for dirty runs; schema and uv lock hashes.
- uv/Python and LangGraph/LangChain/checkpointer/integration versions, installed dependency versions, selected extras/groups, graph definitions/node bindings/state schemas, serving runtime, model/weights/tokenizer/chat-template revisions, hardware/device IDs and allocation/job references.
- Dataset/source/preprocessing/split hashes, item order, teacher/event manifests, seeds, prompt/input/schema resource hashes, and augmentation lineage.
- Learner-visible observations, raw outputs and validation results, all inference attempts, retrieval candidates/selections, decisions, rule diffs, replay outcomes, workload actions, and unresolved conflicts.
- Restricted simulator configurations, intended grades, hidden rules, event schedules, responses, and inference traces, scoped away from the learner and joined only by evaluation.
- Timing/token/resource/energy measurements, budgets and termination reason, cache provenance, checkpoints, metric definitions, uncertainty calculations, and output artifact references.

Large or repeated payloads can use immutable content-addressed references. An experiment's archive must preserve or bundle their full dependency closure; a hash pointing to a deleted cache is not a complete record. Store permitted input/output text in restricted run artifacts; when licences prevent copying, preserve stable item references, source hashes, and reconstruction instructions. Redact secrets before persistence and record redaction rules; never capture unrestricted environment variables or credentials.

List runs from their manifests first; add an index only when searching directories becomes a bottleneck. Generate comparisons from recorded metrics. A tracking dashboard is optional and is never the only record. Release exports and retention policies must not invalidate referenced scientific results.

Distinguish **trace replay** from **fresh model execution**. Stored responses can reproduce recorded trajectories; fresh GPU/serving runs may differ even with matching seeds. Mark diagnostic or unpinned runs separately from confirmatory results.

Scale first by bounded asynchronous inference and parallel independent teacher/method/seed runs. Never parallelize state transitions within the same supervisor stream. Replay calls may run concurrently against an immutable candidate/snapshot; activation waits for the complete result.

Start with one local database per run and aggregate results afterward. Keep active databases outside live OneDrive synchronization; export completed snapshots/reports into the shared project folder. Use a database service behind the same repository contracts only when distributed writers are needed. Defer a vector database until measured retrieval volume warrants it; initial criterion-profile search can operate over indexed case records.

Dataset acquisition may contact original sources; research inference stays on approved BFH/local endpoints. Exclude `.env`, model weights, downloaded datasets, databases, caches, and raw traces from Git. Document release export/redaction so code, teacher rules, permitted logs, and benchmark manifests can be shared without redistributing restricted dataset text.

## 10. Documentation is a maintained deliverable

[`docs/README.md`](../docs/README.md) indexes versioned user guides for supported behavior. [`instructions/README.md`](README.md) indexes design and implementation guidance. Publish a new guide when supported setup, commands, schemas, or outputs change. Follow the [maintenance rules](instruction.md#keeping-instructions-and-docs-current).

| Document | Required content |
| --- | --- |
| `docs/<version>/README.md` | Tested setup, supported commands, outputs, and access requirements for that version |
| `instructions/PLAN.md` and `instructions/STRUCTURE.md` | Intended module ownership, data formats, diagrams, implementation sequence, and test gates |
| `instructions/TODO.md` | Status, test evidence, open decisions, and selected prompt versions |
| `instructions/docs/workflows.md` | Grading, workbench, checkpoint/resume, and configuration contracts |
| `instructions/docs/evaluation.md` | Metrics, reference visibility, held-out protocols, and report reproduction |

Use examples from the actual contracts rather than maintaining a second schema by hand. Explain which inputs are synthetic and which operations require BFH hardware or dataset access.

Each substantive change includes affected documentation, a runnable example or reproduction note, and migration/change notes where behavior or stored formats change. CI builds documentation, checks local links/resource references, and runs offline documentation examples through uv. Public release gates require documentation to match the released schemas, prompts, CLI, and supported execution paths. Keep a requirements-to-document/test mapping so the mandatory requirements in Section 1 remain verifiable.

## 11. Verification and developer workflow

Prioritize tests that protect scientific validity and state integrity:

- Deterministic tests for legal grade scales, rule scope/versioning, and case transitions; profile equivalence/dominance tests when that capability is added. Inject recorded or synthetic model responses in ordinary tests, not a second production grader.
- Authoring tests for invalid drafts, edit and revision lineage, stale approval, rejection, and export of only approved resources. Compare the workbench export and headless import validation.
- Inference contract tests using a fake backend and recorded/synthetic HTTP responses: role resolution, unsupported capabilities, invalid output, retry bounds, cache isolation, and independent samples.
- Telemetry accounting checks: backend versus tokenizer counts, failed/repair attempt usage, cache reuse, overlapping timing spans, energy allocation, unavailable metrics, and aggregation across resumed attempts.
- Transaction and resume tests: interrupted replay cannot activate a candidate; repeated feedback cannot duplicate events; historical grades remain reconstructable.
- LangGraph recovery checks: suspend/restart/resume a supervisor interrupt, isolate method/component thread IDs, recover a commit before a missing checkpoint acknowledgement, reject incompatible saved state, and prevent repeated effects on node re-entry.
- Independent evaluation checks: run metrics without the benchmark/simulator, compare domain-specific suites to hand calculations, keep held-out prediction graphs stateless with respect to learner memory, and reject missing/invalid references without dropping cases.
- Leakage tests: hidden teacher rules, intended grades, future observations, and held-out labels cannot reach learner tasks, retrieval, or traces.
- Dataset and prompt checks: reject duplicate or dangling IDs, mixed-split variants, out-of-range points, modified approved files, missing prompt variables, and references outside the granted scope. Verify that grading projections omit labels and learner metadata.
- Record-completeness checks: a missing prompt/input reference, telemetry sink failure, or unfinished attempt cannot yield a complete run; an archived run can rebuild its report without a mutable working cache.
- Metric/workload tests on hand-calculated streams, including changes of standard, pending cases, and zero-event conditions.
- One network-free workflow acceptance run exercising agreement, disagreement, unresolved cases, separate rule approval, and report reconstruction from fixed responses. Add a complete case-replay guard test for the later case-validated method.
- An explicit opt-in BFH smoke run for endpoint/model capability checks. Ordinary CI requires no GPU, network credentials, or dataset download.

CI uses `uv sync --locked` and `uv run --locked ...` for formatting, linting, types, dependency boundaries, documentation, and the offline test suite. Validate configurations and package resources in the built distribution. Keep slower model comparisons and benchmark studies outside routine CI. No Python environment setup, CI job, notebook, or deployment script may introduce another dependency manager.

Proposed commands, to implement as thin CLI entry points:

```text
uv sync --locked
uv run --locked coadapt data import --source datasets/synthetic_proofs/source.json
uv run --locked coadapt workbench
uv run --locked coadapt run --experiment configs/experiments/smoke.yaml
uv run --locked coadapt run --resume <run_id>
uv run --locked coadapt evaluate --run <run_id>
uv run --locked coadapt evaluate --archive <archive_path>
```

Import stages a draft; approve it through the workbench or the same headless authoring API before running `smoke.yaml`. Execution commands create or join tracked run contexts automatically. CLI output displays the run ID, status, usage, elapsed time, energy coverage, and report location.

## 12. Implementation sequence and completion gates

The proposal allocates 500 hours across overlapping work packages. Keep architecture work within these allocations rather than treating it as an additional project.

| Phase | Proposal allocation | Implement | Completion gate |
| --- | --- | --- | --- |
| 1. Foundation and benchmark | WP1, M1-M3, 125 h | Typed contracts, scoped inference and tracking, synthetic intake and local authoring, prompted graders, then real dataset adapters, harness, and initial baselines | D1.1 at M3: reproducible benchmark v1, independent hand-checked metrics, leakage checks, complete run archives, framework/setup documentation |
| 2. Loop core | WP2, M2-M7, 150 h | LangGraph nodes/subgraphs; profiles; durable checkpoints and supervisor interrupts; versioned stores; precedent/edit/replay/commit services; telemetry | M4 ideal-feature graph prototype; D2.1 at M7: documented, resumable, fully tracked reference loop with tested recovery |
| 3. Diagnosis and instruction learning | WP3, M4-M9, 100 h | Evidence ladder; persistence/statistical signals; cold start; questions; minimal edits; consolidation | D3.1 at M9: diagnosis and personalisation results with complete provenance |
| 4. Main evaluation | WP4, M7-M11, 75 h | Independent evaluator protocols/plugins; baseline integrations; ablations; model comparisons; uncertainty/workload analysis; optional robustness/German checks | D4.1 at M11: K1-K4 and secondary metrics, failure analysis, negative results, reproducible standalone evaluation reports |
| 5. Release and follow-on | WP5, M9-M12, 50 h | Release packaging, documentation audit, resource catalogs, archive/reproduction checks, licence/source audit, publication artifacts, SNSF evidence | M12: documented open release with reproducible run records, paper submission, and SNSF proposal submission |

At M4, compare the ideal-feature loop against learning from every correction. If mistakes and changes cannot be separated even with true profiles, prioritize characterising that limit and the workload required, as specified in the proposal. Infrastructure should support this change in research emphasis without restructuring the repository.

### First implementation slice: a synthetic exam

Finish each numbered step in order. Build the smallest version of the component, test it with fixtures, connect it, and rerun the previous acceptance path. Use the [tracker](TODO.md#baseline-order-and-test-gates) for the matching component prompt and record the gate evidence there.

**Shared fixture.** Import the [synthetic proofs source](../datasets/synthetic_proofs/source.json) and approve one snapshot. In fixed-response tests, use `proofs-q1-complete` for agreement, `proofs-q2-modulo` for `3/4` versus `3.5/4`, and `proofs-q2-product` to check a later prompt after rule approval. One private teacher profile extends the official reference-expansion bonus to any justified equivalent proof. Keep the private profiles, fixed grades, and timeout/override scripts in isolated test fixtures. Expect fresh LLM scores to vary.

#### A. Prepare inputs and a run record

1. **Set up the Python project.**
   - Add the uv project, lock the dependencies used in this slice, and start with `src/coadapt/`. Do not scaffold future packages. Start with one approved backend.
   - **Gate:** a clean environment imports `coadapt` via `uv run --locked`. Core tests do not require a serving credential.
2. **Define the contracts and fixture.**
   - Define `GlobalTask`, `AtomicTask`, `Answer`, scoped rules, `Grade`, teacher actions, and case events in `contracts.py`. Start with the fields in the included data; add ports for actual component boundaries.
   - **Gate:** serialize the fixture, reject duplicate IDs and invalid references or scores, and verify that the learner-facing schema cannot carry simulator-only fields.
3. **Implement one JSON importer and a readiness check.**
   - Read the synthetic source and the pinned external grading exports using the [S03 prompt](prompts/datasets/v2.md). Cache checked downloads, report progress, and preserve missing fields as `null` in drafts. Retain source IDs and file hashes. Publish a snapshot only after review.
   - **Gate:** retain incomplete records in drafts. Reject approval for a missing Question 2 rubric or an unknown question reference. Approve the corrected fixture, reload the pinned dataset, and reject altered approved content. Verify public source row counts and restricted evaluation separation.
4. **Persist run identity and case events.**
   - Create a manifest before tracked execution; write ordered events and telemetry (time, usage, energy coverage). Store `run_id`, `case_id`, and stable operation IDs. Use one local SQLite store per run, outside live OneDrive synchronization.
   - **Gate:** restart after a write and reconstruct the case history by run ID; duplicate operation IDs do not create duplicate events. Unknown measurements stay unavailable, not zero.
5. **Resolve a rubric into a scoped view.**
   - Implement precedence by stable target key; merge unrelated rules and reject same-precedence conflicts. Create different teacher and assistant resolvers or scoped inputs, not one shared view with a prompt to ignore private text.
   - **Gate:** test official fallback, an individual global override, and an atomic exception. A private override appears only in the simulator's resolved rubric unless equivalent guidance later enters through approved visible feedback.
6. **Connect one structured inference gateway.**
   - Pin provider, model, prompt, schema, and role. Use structured output or one JSON response plus local validation. Record usage and failure per call; no automatic repair in the baseline.
   - **Gate:** test with fixed responses first, then verify the approved endpoint's actual structured-response, timeout, and usage capabilities on synthetic data. Reject invalid output without issuing a substitute grade.
7. **Build the local authoring workbench.**
   - Add an authoring service for one item and rule draft. Connect a simple local form: select target and scope, generate, edit or request a revision with feedback, approve or reject, then export. Keep the service headless-testable.
   - **Gate:** generate a Question 2 draft, request that the conclusion be justified, and approve the revised version. The importer accepts the approved snapshot; a rejected or stale revision cannot be published, and an official draft cannot reference private simulator resources.

#### B. Connect the two grades and teacher decisions

8. **Implement the prompted teacher grader.**
   - In `simulator/`, pass the answer and privately resolved rubric to one LLM call. Validate `total`, `rationale`, and cited `rule_ids`; export only a visible score and explanation.
   - **Gate:** one live call grades a synthetic answer with a valid response. With fixed responses, exercise both profiles, malformed JSON, unknown rule IDs, out-of-range scores, and timeouts; failures are logged and leave the case ungraded. No private IDs or traces reach the assistant.
9. **Implement the prompted assistant grader.**
   - Reuse the structured grade task with a different role and the official plus active inferred rules. Save the validated suggestion and rule-version reference before obtaining the teacher's opening grade.
   - **Gate:** one live call returns a valid assistant suggestion. Check the fixture's request: it contains neither the opening teacher grade nor private rules, future answers, or evaluation references.
10. **Add the comparator.**
    - Compare opening scores with a configured tolerance; return a route, score difference, and evidence references. Do not write a grade here.
    - **Gate:** a fixed `3/4` versus `3.5/4` pair with tolerance below `0.5` routes to disagreement. Identical and boundary scores route as configured but still await a teacher decision.
11. **Wire the case graph and checkpoints.**
    - Pin versions; call both graders without revealing opening scores; route agreement/disagreement; pause for a typed teacher action. Append each turn, repeat within the configured budget, and commit only at finalization. Handle invalid grades, timeout, and exhausted turns as unresolved.
    - **Gate:** suspend, restart the process, and resume the same case. Reject an action for a stale request; repeating a valid action does not write a second grade. An exhausted case has no final grade.
12. **Connect scripted teacher dialogue.**
    - Drive the same interaction port with distinct scripted policies for the two teachers. Support asking a question, clarifying a rule, confirming, accepting, and overriding. Forcing a score without explanation must be a valid grade action, not an instruction edit.
    - **Gate:** replay agreement and disagreement without hand-entering actions. A clarification followed by an override records both events and leaves the active inferred rules unchanged.

#### C. Add learning and measure the result

13. **Add case memory.**
    - Index finalized cases by teacher, task/question, sequence, and rule version. Start with exact matches or explicit filters, not embedding retrieval.
    - **Gate:** a previously finalized comparable answer can be cited; cases from the future, another teacher, or the unresolved queue cannot enter the prompt.
14. **Propose one inferred-rule patch.**
    - Map an explicit teacher clarification to a scoped add/edit/retire candidate. Store evidence references and status. An unexplained override alone stays a pending hypothesis.
    - **Gate:** the alternative-proof clarification produces a candidate only for Question 2 and the correct teacher. The next grader still uses the old rules until review.
15. **Review and activate a candidate.**
    - Validate scope, parameters, and conflicts. Preview affected older cases using scope and comparable evidence; this is not full regrading. Require explicit rule approval and commit under an expected rule version.
    - **Gate:** rejection or a stale approval leaves the old version active. Approval changes a later prompt, not any historical grade. Any earlier grade revision requires its own decision.
16. **Evaluate and replay an archive.**
    - Export the public event history, permitted grades, and versioned rule snapshots. Include a separate restricted simulator record, joined only in post-run evaluation. Calculate initial-grade error against named references, unresolved rate, and dialogue effort on a hand-scored trace.
    - **Gate:** a headless run using the two prompts produces an archive. Replaying recorded responses reproduces decisions and version changes without a new model call. Standalone evaluation reproduces the report from that archive with no live grading or writes to assistant memory.

Document the headless and workbench demos, required environment settings, and expected outputs with this slice. Keep live endpoint smoke tests opt-in. Track client/server coverage and all failures even when a run cannot complete.

### Next slices

1. **First research comparison.** Import one public short-answer dataset; freeze licensing, splits, initial rules, and seeds. Compare teacher-only, rubric-only assistant, and adaptive assistant before adding other baselines.
2. **Controlled diagnosis.** Add isolated noise, gradual/conditional drift, and explicit rule changes in separate passes. Add exact-reference and ideal-feature controls, then test the evidence ladder and full replay as a versioned method. Do not replace the first prompted graders.
3. **Optional capabilities.** Add checked structured rule inference or dialogue model calls individually; add weighted criteria and, separately, synthetic-only bias audits after the corresponding tests and a study design. Run independent-family and held-out comparisons under their own declared protocols.
4. **Real-teacher pilot.** After protocol approval, add a teacher mode to the workbench. Pause first for the teacher's independent opening grade, then reveal both scores and resume through typed actions. Test reload/resume, duplicate actions, visibility, and separate grade/rule approval on synthetic data before using real answers. Keep the simulator available.

## 13. Extension checklist

| Change | Where it belongs | Existing consumers should need |
| --- | --- | --- |
| New LLM or endpoint on a supported protocol | `configs/inference.yaml` | Configuration change |
| New serving protocol | `inference.py` and contract tests | Same structured generation interface |
| New runtime prompt or grading behavior | `instructions/prompts/runtime/` and the owning component, with a prompt version or test update as appropriate | Pinned prompt reference and the same output contract |
| New dataset or language | `datasets/<id>/source.json`; add to `datasets.py` if the format differs | Same approved JSON/JSONL snapshot |
| New teacher or scenario | `simulator/` and a restricted profile | Same visible teacher actions |
| New comparison or rule-learning policy | `assistant/` | Same teacher and workflow contracts |
| New workflow variant or baseline | `workflow.py` and `experiments.py` | Versioned method; same run records |
| New metric | `evaluation/` | Same archive, plus any authorized references needed |
| New storage or export backend | `runs.py` | Same append-only events and run IDs |
| New workbench view | `workbench.py` calling authoring or workflow functions | Same snapshots, validation and review actions as the CLI |

Every extension includes documentation, schema/config examples, provenance, and the tracking necessary to compare it in the common harness. Shared inference and telemetry remain the universal access path for both the system and simulator, with separate instances and visibility scopes.

Implementation-time details to verify: BFH endpoint protocol/authentication, model identities and available GPU memory, source dataset access/licences, and the repository host. Keep these as configuration or operational decisions so the scientific components remain reusable.
