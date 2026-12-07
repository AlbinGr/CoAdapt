# Repository guide v0.0.1

This version provides the installable `coadapt` Python package and the shared grading contracts. The [implementation tracker](../../instructions/TODO.md) lists the upcoming importer and later application steps.

## Install and check the package

From the repository root with uv installed:

```powershell
uv sync --locked
uv run --locked python -c "import coadapt; print(coadapt.__file__)"
uv run --locked python -m unittest discover -s tests -v
```

uv selects Python 3.12.10 from `.python-version` and resolves the environment from `uv.lock`. The tests use local files and fixed example records, so they run without model credentials.

## Validate the synthetic proofs data

Run this example from the repository root in PowerShell. It reads the existing exam and JSONL answers directly, validates the records together, and builds the assistant-facing view for one answer.

```powershell
@'
from pathlib import Path

from coadapt.contracts import Answer, DatasetContent, GlobalTask

source = Path("datasets/synthetic_proofs")
task = GlobalTask.model_validate_json((source / "exam.json").read_text(encoding="utf-8"))
answers = [
    Answer.model_validate_json(line)
    for line in (source / "answers.jsonl").read_text(encoding="utf-8").splitlines()
]
dataset = DatasetContent(task=task, answers=answers)
view = dataset.learner_input("proofs-q2-modulo")

print(f"{len(dataset.task.questions)} questions, {len(dataset.answers)} answers")
print(f"{view.answer_id}: {view.question.question_id}, maximum {view.question.max_score:g}")
'@ | uv run --locked python -
```

Expected output:

```text
2 questions, 5 answers
proofs-q2-modulo: q2, maximum 4
```

## What validation covers

| Record | Checks |
| --- | --- |
| Exam, questions, answers, scoped rules | Required fields, stable unique IDs, valid references, and valid question score limits. A derived answer must stay with its parent question and split. |
| Grades | Numeric, finite, non-negative scores. Call `Grade.validate_for(question, allowed_rule_ids=...)` to check the question maximum and authorized rule citations. |
| Teacher actions and events | An action's kind determines its required fields. Events require a typed payload, a positive sequence number, and a timezone-aware timestamp. A finalization event requires a grade decision. |
| Assistant-facing input | Contains the selected answer, question, and official rubric context. The schema rejects extra fields such as source metadata, private teacher rules, and evaluation labels. |

The `datasets/synthetic_proofs` bundle remains a development source. Draft import, snapshot approval, and CLI commands come in the [later implementation steps](../../instructions/PLAN.md#12-implementation-sequence-and-completion-gates).
