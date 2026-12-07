# Planning and implementation instructions

Start with the [repository-wide instructions](instruction.md). Pick the next eligible item in the [implementation tracker](TODO.md), then open its versioned [component prompt](prompts/README.md).

| Resource | Use |
| --- | --- |
| [PLAN.md](PLAN.md) | Canonical repository layout, module ownership, implementation order, and acceptance gates |
| [TODO.md](TODO.md) | Live progress, unresolved decisions, and follow-up work |
| [Component prompts](prompts/README.md) | Implementation briefs for individual modules and integration steps |
| [MY_STRUCTURE.md](MY_STRUCTURE.md) and [STRUCTURE.md](STRUCTURE.md) | Research baseline, data boundaries, and component diagrams |
| [LLM_INFERENCE.md](LLM_INFERENCE.md) | Detailed provider, credential, and client design |
| [Architecture and research index](docs/index.md) | Workflow and evaluation designs, decisions, diagrams, and literature |
| [User documentation](../docs/README.md) | Versioned setup and usage for the capabilities available in the repository |

For a change to repository structure, update the [canonical tree](PLAN.md#3-proposed-repository-structure) and the affected prompts and docs. Track progress in `TODO.md`. The build order and gate definitions live in [PLAN.md](PLAN.md#12-implementation-sequence-and-completion-gates).
