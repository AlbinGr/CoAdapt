# Inference design

This component starts in the [static-grading stage](../PLAN.md#build-order). The first pass needs one structured call for one answer with the official rubric. Use the [prompt library](prompt-library.md) for messages and the expected response.

## First grading call

1. Resolve one backend, a pinned model, its generation settings, and the grader's input scope.
2. Assemble the documented grading context. In the official-only stage, use empty inferred-rule and example lists. Render the system and task messages and dispatch one request through the shared inference gateway. [Prompt rendering](prompt-library.md#rendering-and-validation)
3. Parse the response with the Pydantic `GradeProposal` model and validate it against the request's `GradingContext` to check the point cap and citations. Record invalid or timed-out requests as failures and leave the score unresolved.

The provider profile configures the chat client and its response format. The assistant wraps that client in a grading Runnable and validates responses with Pydantic. [Model clients](../../src/inference/README.md) · [Assistant grading](../../src/assistant/README.md) · [Grading workflow](workflows.md)

## Backend and settings

The implemented adapters are BFH MLMP and Ollama. Each has a separate model YAML profile. The Ollama profile can set GPU offload and context-window options. Use `--inference-config` to select the profile and `--inference-set` to override its settings.

Keep endpoint and capability settings, model revision, generation settings, and role bindings explicit. Bind separate roles for the assistant and simulator as they are introduced. Read credentials from the process environment and redact them from requests recorded for replay, logs, and run manifests.

## Trace and recovery

Record the effective backend, model and tokenizer revisions, prompt and input hashes, output schema, rule snapshot, ordered example IDs, timing, and outcome for each request. Keep provider-reported tokens distinct from estimates. Track each physical attempt and its coverage once, even when another run can reuse a recorded response. Later run records can include client and server resource measurements and energy estimates with their stated provenance.

Verify the first integration with fixed responses for valid output, invalid JSON, bounds, unknown rule or example IDs, and timeout. Use a separate synthetic smoke run to check the approved endpoint and capture the effective model identity and available usage fields.
