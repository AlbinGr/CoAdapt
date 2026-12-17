# Development guide

Use the [implementation plan](../PLAN.md) to pick up the current milestone. The installed Python project currently exposes the [data package](../../src/data/README.md) and its inspection commands.

## Setup and verification

Run from the repository root.

```sh
uv sync --locked
uv run --locked python -m unittest discover -s tests
uv run --locked coadapt-data inspect datasets/synthetic_proofs/source.json
```

Manage Python dependencies with uv and update `uv.lock` when intentionally changing them. Verify data and prompt behavior with the bundled fixture. As model calls are added, use fixed or recorded responses for routine tests and keep live inference checks explicit.

## Component and data boundaries

- Keep schema and data validation in `src/data/`. Add headless grading, simulation, workflow, and evaluation services in stages. CLI and workbench entry points call those services.
- Project a single answer into the grader. Keep source labels and simulator truth in separate stores and outside assistant inputs, checkpoints, caches, and traces.
- Pin the dataset, rubric, model, prompt content and versions, and run settings. Save ordered case events, decision references, failures, and usage as they are introduced. Report resource and energy coverage when available.
- Keep official rubric content with the dataset. Update a [runtime template](prompt-library.md) with a new version when its model-facing text or fields change. Update the corresponding guide when supported commands or contracts change.
