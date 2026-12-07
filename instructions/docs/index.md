# Architecture documentation

Start with [MY_STRUCTURE.md](../MY_STRUCTURE.md) for the grading baseline and the [planning index](../README.md) for design, build order, and current progress.

| Document | Purpose |
| --- | --- |
| [Component architecture](../STRUCTURE.md) | Diagrams for assistant-teacher exchange, case routing, local authoring, and post-run evaluation |
| [Repository plan](../PLAN.md) | Shallow module layout, concrete build/test gates, run records, and research extensions |
| [Dataset layout](../PLAN.md#data-and-dataset-layout) | What belongs in the repo, approved snapshots, and restricted local data |
| [Synthetic dataset example](../../datasets/synthetic_proofs/source.json) | Development-only source manifest, exam, and five authored responses |
| [LangGraph and LangChain workflows](workflows.md) | Structured grading calls, separate grade/rule review, workbench boundaries, and pause/resume |
| [Shared LLM inference provider](../LLM_INFERENCE.md) | MLMP and local inference, credentials, and the text, chat, LangChain, and LangGraph interfaces |
| [Post-run evaluation](evaluation.md) | Archive-only metrics, reference boundaries, comparisons, and optional later protocols |
| [Architecture decision](decisions/0001-framework-and-evaluation.md) | Accepted responsibilities and how they apply to the first slice |
| [Literature review](deep-research-report.md) | Research evidence, threats to validity, and later scientific controls |

The editable Mermaid sources and rendered SVGs are in [diagrams](diagrams/01-modules.mmd). See the [versioned usage guides](../../docs/README.md) for current renderer instructions and supported commands.
