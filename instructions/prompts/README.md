# Versioned prompts

## Component implementation prompts

Each `<component>/vN.md` is a coding brief. Start from the matching step in the [implementation tracker](../TODO.md), which links to the selected prompt revision. Use the [canonical layout and gates](../PLAN.md) to verify file ownership, dependencies, and completion. Prompts that cover several steps apply only to the requested step or scope.

When a prompt's implementation scope, interface, or acceptance criteria changes, create the next numbered Markdown file, retain prior revisions, and update the tracker link. Correct spelling and broken links in place when they leave behavior unchanged. See the [maintenance rules](../instruction.md#keeping-instructions-and-docs-current).

## Runtime model templates

Place templates that are rendered into model requests under `runtime/<task>/vN.txt`. Record the runtime template path, version, hash, and schema version with the run. Pin new versions explicitly in experiment configuration. The [prompt resource rules](../PLAN.md#7-prompts-and-approved-input-references) define allowed rubric, example, and model inputs.

Runtime templates will be introduced with the corresponding grader or authoring implementation.
