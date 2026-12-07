---
name: coadapt-scripts
description: Build or change coadapt Python scripts, CLI commands, experiment runners, and YAML settings, including uv setup and reproducible execution.
---

# Co-adaptation scripts and configuration

Read the [repository-wide instructions](../../../instructions/instruction.md) and the relevant [implementation step](../../../instructions/PLAN.md#12-implementation-sequence-and-completion-gates). Check which entry points and settings models already exist before adding code or running a documented command.

Use the [tracker](../../../instructions/TODO.md) to select the component prompt and identify the preceding gate.

1. Put reusable behavior in its owning `src/coadapt/` module. Let the CLI and workbench parse inputs, then call the same headless service. Keep LangGraph routing in the workflow and model calls behind the shared inference gateway.
2. Reuse the existing settings loader and typed models when available. Put model and endpoint choices in `configs/inference.yaml` and experiment selections in `configs/experiments/<name>.yaml`. Pass only the resolved settings needed by each component.
3. For run commands, enter the tracked run context before executing the workflow. Save the resolved, redacted settings and pin dataset, prompt, model, and software versions. Keep the post-run evaluator able to read an existing archive independently.
4. Run isolated checks through uv, then rerun the prior integration path. For config changes, test both valid settings and invalid references. For workflow changes, use the [synthetic source bundle](../../../datasets/synthetic_proofs/source.json) and fixed responses where applicable.
5. Update the tracker revision, status, and gate evidence. When ownership, interfaces, or verification change, update the plan and versioned component prompt. When usage changes, update the versioned user docs with tested commands. Follow the [maintenance rules](../../../instructions/instruction.md#keeping-instructions-and-docs-current).
