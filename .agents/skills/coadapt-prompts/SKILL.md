---
name: coadapt-prompts
description: Write and maintain coadapt component implementation prompts and runtime model templates for grading, teacher simulation, and rule drafting.
---

# Co-adaptation prompts

Use the [prompt index](../../../instructions/prompts/README.md) and [maintenance rules](../../../instructions/instruction.md#keeping-instructions-and-docs-current) to choose the prompt type and version.

## Component implementation prompts

Use the canonical [layout](../../../instructions/PLAN.md#3-proposed-repository-structure) and [test gates](../../../instructions/PLAN.md#12-implementation-sequence-and-completion-gates). Give each brief its owning module, step IDs, implementation scope, and ordered checks. Link detailed design instead of copying it. For a substantive change, add the next prompt revision and update the [tracker](../../../instructions/TODO.md), including its revision and date.

## Runtime model templates

Read the [resource rules](../../../instructions/PLAN.md#7-prompts-and-approved-input-references) and [inference workflow](../../../instructions/docs/workflows.md#langchain-tasks-and-provider-integration). Keep model-facing text in `instructions/prompts/runtime/<task>/vN.txt`. Identify the owning role, declared variables, scoped inputs, and structured output contract. Keep rubric content and examples in approved resources and use only approved development examples.

Validate rendering and structure with synthetic inputs and fixed responses. Inspect assistant requests for private rules, evaluation labels, and held-out examples. Run checks through uv. Add a new template version for changed model-facing content or variables, update the selecting experiment when adopted, and record the version, hash, and schema in the run. Update the relevant tracker entry and versioned usage docs when adoption changes user behavior.
