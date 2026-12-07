# Repository-wide instructions

Revision: 1

Start with the [planning index](README.md) and [implementation tracker](TODO.md). Follow the order and test gates in [PLAN.md](PLAN.md#12-implementation-sequence-and-completion-gates). The [synthetic proofs dataset](../datasets/synthetic_proofs/source.json) is available for development.

## Python environment and commands

- Use uv for Python environments, dependencies, and commands in development, CI, notebooks, and experiment reproduction. `uv sync --locked` creates or updates the project `.venv` from the lockfile. Use `uv venv` when an explicit environment creation step is needed.
- Declare Python and dependencies in `pyproject.toml`, pin the interpreter in `.python-version`, and track `uv.lock` when bootstrapping the package. Use `uv add` and `uv remove` for dependency changes and `uv lock` for intentional lock refreshes.
- Run scripts, tests, and project commands from the repository root with `uv run --locked ...` once the lockfile exists. For standalone Python utilities before the package exists, use `uv run --no-project ...`.

## Scripts and configuration

- Keep CLI and workbench entry points thin. Put reusable grading, simulator, workflow, experiment, and evaluation logic in their owning modules under `src/coadapt/`. Pass typed inputs so these modules can run independently of the CLI and orchestration.
- Load and validate `.yaml` at startup. Use `configs/inference.yaml` for backend, model, generation, and role settings. Use `configs/experiments/<name>.yaml` for the dataset snapshot, split, method, teacher profile reference, prompt versions, and seed.
- Keep defaults in the typed settings model. Reject invalid settings and dangling references before running. Read credentials from environment variables and save resolved settings with secrets redacted in the run manifest.

## Prompts and grading boundaries

- Keep [component implementation prompts](prompts/README.md#component-implementation-prompts) in `instructions/prompts/<component>/vN.md` and [runtime templates](prompts/README.md#runtime-model-templates) in `instructions/prompts/runtime/<task>/vN.txt`. Keep official rubrics with the dataset and private simulator material in the restricted local store.
- Record independent opening grades before either party sees the other's score. The teacher authorizes the final grade. Rule approval and revision of a historical grade each require their own decision.
- Give the assistant only its authorized inputs and visible teacher feedback. Keep private simulator truth and evaluation labels outside assistant prompts, state, caches, and logs. Run post-run evaluation against saved archives.
- Use synthetic inputs and fixed or recorded model responses for routine verification. Keep run manifests traceable to their resolved configuration, inputs, model and prompt versions, and outputs.

## Keeping instructions and docs current

- Update the [repository tree](PLAN.md#3-proposed-repository-structure), ownership, and acceptance gates when those change. Increment the revision of the affected instruction or design document for substantive changes. Keep work status and test evidence in [TODO.md](TODO.md). Increment its revision and date whenever it changes.
- Create a new numbered component prompt when its scope, interface, or verification changes. Create a new runtime template version for changes to model-facing text or variables. Preserve old versions and update the tracker or experiment reference that selects the new version.
- When supported setup, commands, schemas, or outputs change, publish a new versioned guide under [`docs/`](../docs/README.md) and update its index. Verify examples against the described implementation. Keep future commands and unverified gates in the plan and tracker. Correct editorial errors in place.

## Task-specific skills

- Use [`$coadapt-scripts`](../.agents/skills/coadapt-scripts/SKILL.md) for Python entry points and YAML settings.
- Use [`$coadapt-prompts`](../.agents/skills/coadapt-prompts/SKILL.md) for component prompts and model templates.
