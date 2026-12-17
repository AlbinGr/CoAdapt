# CoAdapt

CoAdapt studies whether a grading assistant can learn a teacher's standard as readable instructions and use earlier decisions to help identify grading mistakes, hidden criteria, and changes of standard. The teacher authorizes the final grade. [Project description](project_description.pdf)

**Current work is prompt-library review.** Preview how the official instructions, scoped inferred rules, exercise, and graded examples become a model request, then compare the expected grade with the output schema. [Prompt library](docs/prompt-library.md) · [Prompt preview notebook](prompts/preview.ipynb) · [Teacher-bias catalog](docs/teacher-biases.md)

| Read | For |
| --- | --- |
| [Plan](PLAN.md) | Current stage, build order, and acceptance checks |
| [Architecture](docs/workflows.md) | Component responsibilities, grading workflow, and information boundaries |
| [Documentation index](docs/index.md) | Data, inference, evaluation, development, and research references |

## Folder layout

```text
instructions/
  README.md                  Starting point
  PLAN.md                    Build order and acceptance checks
  project_description.pdf    Research proposal
  docs/                      Architecture, data, evaluation, and reference guides
  prompts/                   Generated schemas and preview notebook
```
