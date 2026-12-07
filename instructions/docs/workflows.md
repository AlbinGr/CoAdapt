# LangGraph and LangChain workflow design

Status: implementation specification. [MY_STRUCTURE.md](../MY_STRUCTURE.md) defines the first grading loop; [STRUCTURE.md](../STRUCTURE.md) shows its information flow and [PLAN.md](../PLAN.md#12-implementation-sequence-and-completion-gates) gives the build and test order.

## Responsibilities

| Layer | Responsibility | Planned owner |
| --- | --- | --- |
| LangGraph | Typed state, transitions, interrupts, and checkpoint/resume | `coadapt.workflow` |
| Grading and assistant | Rule resolution, structured grades, comparison, case memory and inferred-rule proposals | `coadapt.grading`, `coadapt.assistant` |
| LangChain provider integration | Resolve an allowed role and run one structured model call with timing and usage | `coadapt.inference` |
| Dataset intake and authoring | Normalize inputs, validate fields, review drafts, freeze approved versions | `coadapt.datasets`, `coadapt.authoring` |
| Run setup and records | Inject services, store case events, and replay from the run record | `coadapt.experiments`, `coadapt.runs` |
| Local workbench | Present input review and later real-teacher actions without duplicating validation | `coadapt.workbench` |
| Post-run evaluator | Read archived evidence and produce reports, outside the live graph | `coadapt.evaluation` |

LangGraph's Graph API supplies explicit state/node/edge composition; LangChain supplies standard model interfaces. We adopt those responsibilities while keeping scientific policies in project-owned services. Sources: [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [model integration](https://docs.langchain.com/oss/python/langchain/models).

## Graph composition

Start with one named graph factory in `workflow.py`. Inject small typed functions for grading, comparison, teacher interaction, and persistence. Validate configuration before building the graph; never load arbitrary imports or model-generated graph definitions. Introduce another factory when an experiment needs genuinely different transitions.

The first graph pins a case snapshot, records the assistant suggestion, collects the independent teacher opening grade, compares, then waits for teacher action. Record both grades before either is revealed. Invalid outputs leave the case unresolved. Agreement still needs confirmation. Disagreement can loop through evidence and clarification until a decision or a limit. After the grade is committed, inferred-rule review is a separate optional path for later cases. Add diagnosis and full case replay as subgraphs only when needed by the research method.

Use the same method interface for a full graph, a static baseline, or another implementation. The benchmark adapter submits items and supplies visible feedback; it does not duplicate graph scheduling. Separately identify ablations and their reduced safeguards in method/run metadata.

An experiment should pin inputs and options, not replicate the node wiring. For example, after approving a synthetic snapshot:

```yaml
id: synthetic_smoke
dataset:
  id: synthetic_proofs
  version: v1
  split: development
teacher:
  mode: simulated
  profile: alternate_proof_v1
method: adaptive
score_tolerance: 0.25
max_dialogue_turns: 3
seed: 17
```

The run manifest resolves the dataset hash, graph/state version, model settings, and prompt references. The example profile ID resolves only inside the simulator; the assistant never receives the profile or its configuration. Changing an input or implementation creates a new run, not a change to an archived case.

LangGraph owns when nodes run; application services check whether a case or candidate rule can be committed. A patch must pass scope, bounds, and conflict checks and separate teacher approval. The baseline previews likely affected cases; the later case-validated method requires complete replay. No model output can bypass the configured gate.

## State and runtime dependencies

Planned learner state includes:

- Run/case/teacher and task/answer IDs; pinned dataset, rubric, and active inferred-rule versions.
- The opening assistant suggestion, visible teacher grade, comparison result, and relevant finalized case references.
- Typed requests and responses, dialogue count and deadline, candidate rule references, pending/unresolved status, and committed operation IDs.
- Graph/state versions and attempt correlation IDs. Add profile, diagnosis, and replay artifact references only in variants that use them.

Serialize small typed records and immutable artifact references. Inject clients, repositories, bank loaders, telemetry handlers, and credentials through runtime dependencies. Simulator-private standards, event labels, and evaluation reference answers must never be serialized into learner state, inherited callback metadata, or checkpoint payloads.

A distinct state schema, checkpointer namespace, role registry, and trace sink are required for a simulator graph or active evaluation graph. An evaluator receives a frozen model/standard snapshot through an explicit interface, not the live learner's repositories.

## Supervisor interaction and resume

Use a stable run/component/supervisor-stream thread identity and a durable checkpointer. A dedicated review node exposes a JSON-serializable visible request through `interrupt()`. An interaction adapter obtains the human or simulator response; the caller resumes the matching graph with validated feedback using `Command(resume=...)`. These APIs and persistence requirements are documented in [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

| Request | Allowed response and effect |
| --- | --- |
| Opening grade | The simulated grader returns a visible grade; the human adapter prompts for a score without showing the assistant suggestion. Validate score bounds before comparison. |
| Grade discussion | Ask or clarify to continue; confirm, accept, or override to authorize a final grade. Rationale is optional on an override. A timeout or turn limit leaves the case unresolved. |
| Inferred-rule review | Approve or reject a specific patch and expected version. Approval activates that version for later cases only. It does not authorize editing older grades. |

Store review-request IDs and accept a response once. Check that it belongs to the suspended run, request, standard version, and snapshot. A retry of the same response returns the recorded outcome; a conflicting response requires an explicit new resolution event. Separate review nodes from write operations so re-entry cannot repeat a committed effect.

Keep the same thread across attempts that resume one logical run. Forking a workflow or experimental branch creates a new run/thread and a copied or referenced immutable domain snapshot. The simulator returns only the visible observation contract; the harness retains its truth privately.

## Local workbench

The first screen is an authoring client, not part of the grading graph. It calls the same headless service as the CLI. Create or import a question and draft one rule with a chosen destination: official rubric or private simulator profile. Record source/prompt/model references and reviewer edits or feedback. Revision produces a new draft; only explicit approval publishes an immutable version. Official data use the shared [dataset format](../PLAN.md#data-and-dataset-layout); private profiles are published separately.

Add a teacher view after resume is working. It loads only the authorized review request and submits a typed reply, then resumes the same thread. Refreshing the page must not start a duplicate case or expose the assistant suggestion before the opening grade is saved. Authoring permissions, teacher review access, and evaluator-only data are separate. See [the workbench plan](../PLAN.md#71-local-authoring-and-hitl-approval).

## Checkpoints, domain memory, and recovery

LangGraph checkpoints hold execution progress. Validated standards, cases, and audit history remain authoritative in transactional domain repositories. Persistent checkpoint storage is required for interrupted/restarted runs; in-memory savers are confined to unit tests. Initial implementation uses a supported SQLite checkpointer; distributed workers can later use another persistent backend. See [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

Treat checkpoint and domain writes as separate persistence boundaries:

1. A node computes a candidate effect and a stable operation ID.
2. The commit service validates the appropriate approval, the configured impact/replay gate, scope, and expected version.
3. The domain transaction writes the result and audit event under that operation ID.
4. The node returns the committed artifact/version reference for checkpointing.
5. If the process fails before the checkpoint records that reference, re-entry looks up the already committed operation and returns it.

Persist outbound inference identities and responses for reuse on recovery. An absent response/acknowledgement is recorded as unknown, not proof of no compute. The design provides deduplicated domain effects; it does not promise exactly-once remote inference or an atomic transaction spanning independent stores. Re-entry/retry risks are covered in [LangGraph fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance).

Record graph/node/subgraph, framework, checkpointer, and state schema versions. Reject incompatible resumes unless a tested migration or explicit fork is supplied. Replaying a workflow using recorded responses checks execution; regrading a historical snapshot under a candidate rule measures scientific impact. Neither operation overwrites a finalized grade.

## LangChain tasks and provider integration

Render a versioned template from `instructions/prompts/runtime/` and use the generation interface in `inference.py`. For each baseline grader, make one call and validate `total`, brief `rationale`, score bounds, and cited `rule_ids` against its resolved rubric. Use native structured output if the endpoint supports it, with one locally parsed JSON response as the fallback. Record invalid results and timeouts and leave the grade pending review. Baseline grading uses a single call without repairs or judges.

Approved tool wrappers call injected retrieval/evidence/domain services. Prefer explicit graph paths for required review/commit decisions. Any task needing an internal tool loop has a recorded maximum step/token budget and can access only its scoped tools. It cannot mutate graph structure, activate rules, or read another component's banks.

LangChain model messages can carry usage metadata, and callbacks support invocation tracing. Normalize these into the project ledger, with pinned-tokenizer fallback when the backend omits usage. The usage documentation is in the [LangChain model guide](https://docs.langchain.com/oss/python/langchain/models#token-usage).

The gateway owns physical-request accounting and budgets. Map framework invocation IDs to project request/span IDs. Do not count a model callback, its parent chain, and its graph node as three token charges. Keep logical cache-served usage, newly generated usage, repair attempts, and node re-entry distinct. Coordinate provider SDK, gateway, and graph retries so their limits do not multiply unnoticed.

## Tracking and execution environment

All graphs and evaluation protocols start inside the mandatory tracked run context. Persist effective graph definitions, prompt/input versions, messages/results, transitions, interrupts, checkpoints, domain changes, retries/failures, tokens, timing, resource measurements, CodeCarbon outputs, and coverage.

Run locally against approved BFH endpoints with local trace sinks by default. A hosted tracing/export adapter is optional and must respect each component's visibility and data policy. No external tracing service is required for checkpointing, inference, reports, or complete archives.

Manage compatible framework/provider/checkpointer dependencies with uv, commit the resolved lock, and execute development/CI/experiments with `uv run --locked ...`. Add only integrations actually used by the configured BFH services. Upgrade the framework and lock together with state/resume compatibility checks.

## Required verification

- Compile graphs from valid configs and reject incompatible stage/domain/schema/policy combinations.
- Inject fixed or recorded model responses for repeatable workflow tests. Smoke-test both live prompts on synthetic answers separately.
- Suspend at each review point, restart the process, and resume with the intended feedback exactly once.
- Recover a committed operation whose following checkpoint was not acknowledged.
- Isolate checkpoints, callbacks, role registries and caches across assistant, simulator, authoring, evaluator, methods, and experimental branches.
- Test that the UI and CLI accept the same approved snapshots, and that teacher review cannot reveal the assistant's score before the teacher commits an opening grade.
- Bound and audit transport retries, graph node retries, tool loops, and semantic repairs.
- Recompute reports from complete archives, including framework lineage and partial/failed attempts.

Documentation examples and API specifics must be checked against the uv-locked implementation versions. Official framework documentation was checked on 2026-11-17 for this architecture revision.
