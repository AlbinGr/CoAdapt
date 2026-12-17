# LangGraph orchestration, LangChain integration, and independent evaluation

Accepted on 2026-11-17 for framework and evaluation ownership. The [current build order](../../PLAN.md#build-order) begins with prompt design and fixture review. The framework integrations apply when the corresponding runtime components are introduced.

## Decision

- LangChain provides model integration through the inference gateway. The static baseline uses one structured prompted call per answer.
- LangGraph owns stateful routing, teacher interruption and resumption, and checkpoints once interactive cases need them.
- Domain services own case decisions, rule versions, and replay. The teacher authorizes final grades and rule decisions separately.
- Dataset intake prepares normalized data and reviewed inputs. The experiment harness configures and schedules runs. A separate post-run evaluator owns metrics and reports from immutable, authorized records.
- A simulated teacher can use private rules and scripted dialogue through the same interaction contract a teacher could use later. Private truth remains within the simulator and authorized evaluation.

## Consequences

Grading, domain services, and metrics can be tested without an orchestration framework. Pin the inputs, prompt versions, and model settings for each run. Once orchestration is in use, record its state and framework versions and make repeated domain writes safe on resume. Use local run records as the source for reports. See the [workflow design](../workflows.md) and [evaluation design](../evaluation.md).
