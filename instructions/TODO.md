# Implementation tracker

Revision: 3  
Updated: 2026-12-07  
Current milestone: first synthetic grading run  
Next eligible step: S04

## Baseline order and test gates

Follow the [implementation sequence in PLAN.md](PLAN.md#12-implementation-sequence-and-completion-gates). For each step, run isolated tests first, wire in the verified component, and rerun the previous acceptance path. Use the [development fixture](../datasets/synthetic_proofs/source.json) and fixed responses for repeatable tests. Run live endpoint checks only where the plan requires them and keep them opt-in.

Use `todo`, `in progress`, `blocked`, or `done` in the status column. Add a short evidence reference for each completed test gate and a blocker or decision reference when blocked. Increment the revision and update the date whenever the tracker changes. Preserve step IDs and completed evidence when the plan changes.

| ID | Step | Prompt | Status | Gate evidence |
| --- | --- | --- | --- | --- |
| S01 | Set up the uv project | [Foundation v1](prompts/foundation/v1.md) | done | Fresh locked uv sync installed `coadapt` and imported it from site-packages on Python 3.12.10. [Setup evidence](../docs/v0.0.1/README.md#install-and-check-the-package) |
| S02 | Define contracts and fixture | [Foundation v1](prompts/foundation/v1.md) | done | 13 offline contract tests passed. The two questions and five answers round-trip, and validation rejects invalid IDs, scores, events, and extra private fields. [Contract tests](../tests/test_contracts.py) |
| S03 | Import and approve a dataset snapshot | [Datasets v2](prompts/datasets/v2.md) | done | Five public drafts contain 27,989 answers. Synthetic v1 approval, reload, null review, invalid references, and tamper rejection verified. [Tests](../tests/test_datasets.py) · [Usage](../docs/v0.0.2/README.md) |
| S04 | Track runs and persist case events | [Run records v1](prompts/run_records/v1.md) | todo | — |
| S05 | Resolve rubrics by scope | [Grading and assistant v1](prompts/grading/v1.md) | todo | — |
| S06 | Connect the structured inference gateway | [LLM inference v1](prompts/llm_inference/v1.md) | todo | — |
| S07 | Build the local authoring workbench | [Authoring v1](prompts/authoring/v1.md) | todo | — |
| S08 | Implement the prompted teacher grader | [Simulator v1](prompts/simulator/v1.md) | todo | — |
| S09 | Implement the prompted assistant grader | [Grading and assistant v1](prompts/grading/v1.md) | todo | — |
| S10 | Compare opening scores | [Grading and assistant v1](prompts/grading/v1.md) | todo | — |
| S11 | Route cases and resume checkpoints | [Workflow v1](prompts/workflow/v1.md) | todo | — |
| S12 | Connect scripted teacher dialogue | [Simulator v1](prompts/simulator/v1.md) | todo | — |
| S13 | Add scoped case memory | [Rule learning v1](prompts/rule_learning/v1.md) | todo | — |
| S14 | Propose inferred-rule patches | [Rule learning v1](prompts/rule_learning/v1.md) | todo | — |
| S15 | Review and activate rule candidates | [Rule learning v1](prompts/rule_learning/v1.md) | todo | — |
| S16 | Run, evaluate, and replay a synthetic archive | [Experiments and evaluation v1](prompts/evaluation/v1.md) | todo | — |

## Open decisions

Resolve the applicable decisions before collecting experimental results. Keep approved values in the corresponding versioned config, study protocol, or architecture decision and link the evidence here.

| ID | Decision | Status |
| --- | --- | --- |
| D01 | Select the pilot dataset and define which missing materials may be generated and who approves them. | todo |
| D02 | Set grading tolerance, wait/turn limits, and evidence criteria for inferred rules. Exercise these values on the synthetic fixture. | todo |
| D03 | Define simulator profiles and fault schedules, evaluation splits, and comparison criteria for adaptive and baseline methods. | todo |
| D04 | Confirm retention, approved model providers, and available client/server energy measurement or estimation. | todo |
| D05 | Record the synthetic fixture's licence before including its payload in a public release. | todo |

## Follow-up work

| ID | Item | Gate or dependency | Status |
| --- | --- | --- | --- |
| F01 | Add the Ollama adapter | Extend the verified S06 gateway with the same contract and a local synthetic smoke test. [Provider design](LLM_INFERENCE.md#local-ollama) | todo |
| F02 | Add optional offline Transformers inference | Start when needed for a study, after S06. Check pinned snapshots and offline usage accounting. [Provider design](LLM_INFERENCE.md#local-hugging-face-transformers) | todo |
| F03 | Run the first public short-answer comparison | Complete S16, confirm licensing and splits, and follow the [research slices](PLAN.md#next-slices). | todo |
| F04 | Add controlled diagnosis and optional research capabilities | Sequence noise, drift, rule changes, and additional protocols as described in the [research slices](PLAN.md#next-slices). | todo |
| F05 | Connect a real teacher | Obtain protocol approval and pass the synthetic recovery and visibility gates in the [pilot plan](PLAN.md#next-slices). | todo |
