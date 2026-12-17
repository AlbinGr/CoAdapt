# Exam data schema v1

The [Python package](../../src/data/README.md) is the shared data layer for exam
authoring, grading, and local inspection. It uses Pydantic for validation,
JSON/JSON Lines for exchange, and flat rows for notebooks and tables. No
database, model call, or workflow engine is required to read an exam.

## What is linked

```mermaid
erDiagram
    DATASET_CONTENT ||--|| EXAM : contains
    EXAM ||--|{ QUESTION : contains
    QUESTION ||--o{ ANSWER : receives
    QUESTION ||--o{ GRADE : supplies_scale_for
    ANSWER ||--o{ GRADE : is_scored_by
    GRADE_BOOK ||--o{ GRADE : records
```

| Record | Contents and identity |
| --- | --- |
| `DatasetContent` | One versioned dataset (`dataset_id`, `version`), one `Exam`, and zero or more `Answer` records. |
| `Exam` | `exam_id`, `name`, shared instructions, official rules and criteria, optional runtime prompt references, and an ordered list of questions. |
| `Question` | `question_id`, the learner-facing prompt, positive `max_score`, optional `reference_answer`, and optional question-specific instructions, rules, and criteria. |
| `Answer` | `answer_id`, `question_id`, text, and an explicit `development` or `held_out` split. An optional `source_ref` is an opaque audit ID. An optional `parent_answer_id` links a variant to an answer in the same question and split. |
| `GradeBook` | A separate record for one dataset version, `run_id`, and `teacher_id`. An empty list of grades is valid. |
| `Grade` | `grade_id`, `case_id`, `question_id`, `answer_id`, stage, and total points. It can also record a rationale, criterion scores, cited rule IDs, rubric/rule-set versions, and the prompt version. |

Question, answer, and rubric rule IDs are unique within an exam. Join grades
using the dataset version and answer ID, not answer text or row number.
Validation rejects dangling references, mismatched grade questions, cyclic or
cross-split answer lineage, and scores outside the applicable bounds.
Identifiers are scoped to their containing dataset or grade book; they do
not have to be globally unique.

## Prompts, instructions, and criteria

- `Question.prompt` is the actual question. `instructions` can carry shared
  exam guidance or question-specific grading directions. If none exists, use
  `null`; do not invent instructions to satisfy the schema.
- `Rule` is official rubric text, with a stable `rule_id`, `target_key`, and
  optional typed parameters. Place shared rules on the exam and specific rules
  on the question. The schema preserves both scopes; it does not resolve
  competing rules or activate inferred rules.
- `Criterion` is a named scoring dimension with an ID and point cap, and an
  optional positive weight. A question criterion with the same ID replaces
  the shared definition for that question. Criterion scores are optional;
  they are bounded independently and **do not** calculate or change the total.
- `PromptRef` records a template ID and version, for example `grade_answer`
  at `v1`. Use `Exam.prompt_refs` to list selected templates and
  `Grade.prompt_ref` to record one actually used. Template text lives in the
  [prompt catalog](../../datasets/prompts/catalog.v1.json). Unused lists can be empty. The
  [prompt library](prompt-library.md) defines the grading request built
  from these data records, scoped inferred rules, and retrieved precedents.

`assistant_opening`, `teacher_opening`, and `teacher_final` are separate
grades, with at most one record per stage per case. A final grade requires a
`decision_ref` to the teacher's decision. Validation checks the reference is
present, not that it represents an authorized event in a run ledger.
An unfinished case can have no final record; this is not a score of zero.

## Inspect the bundled exam

Run these commands from the repository root:

```sh
uv sync --locked --inexact
uv run --locked coadapt-data inspect datasets/synthetic_proofs/source.json
uv run --locked coadapt-data inspect datasets/synthetic_proofs/source.json --question q2 --format json
uv run --locked coadapt-data schema dataset
uv run --locked coadapt-data schema grades
```

The table should show two questions and five development answers: two for
`q1` and three for `q2`. `--format json` gives the same counts as structured
rows. A `-` in the table (or `null` in JSON) means no grade book was loaded;
with `--grades /path/to/grades.json`, `0` means the supplied book has no
records for that question. The inspector never prints answer text or grade
rationales. Use it on a local authorized copy of the data.

## Work with the data in Python

```python
from pathlib import Path

from data.access import DatasetView, read_source
from data.models import DatasetContent

content = read_source(Path("datasets/synthetic_proofs/source.json"))
view = DatasetView(content)

question = view.question("q2")
answers = view.answers_for_question(question.question_id)
request = view.learner_input(answers[0].answer_id)
rows = view.question_rows()  # list of dictionaries: also usable in pandas.DataFrame(rows)

assert DatasetContent.model_validate_json(content.model_dump_json()) == content
```

Lookups raise `KeyError` for an unknown ID; a known question with no
submissions returns an empty tuple. [`LearnerInput`](../../src/data/models.py)
is an explicit one-answer projection. It carries official context but not
grades, split tags, source IDs, other answers, or private rules. Build the
grading context from that projection and any authorized prompt supplements.
The projection preserves answer text. Review real submissions for personal
identifiers before grading.

The following example constructs two synthetic grades for one answer. They
are illustrative values, not labels shipped with the source:

```python
from data.grading import Grade, GradeBook

case = {
    "case_id": "demo-q2",
    "question_id": "q2",
    "answer_id": "proofs-q2-modulo",
    "rubric_version": "v1",
}
book = GradeBook(
    dataset=content.dataset,
    run_id="demo",
    teacher_id="synthetic-teacher",
    grades=(
        Grade(**case, grade_id="g1", stage="assistant_opening", total=3),
        Grade(**case, grade_id="g2", stage="teacher_final", total=3.5, decision_ref="demo-decision"),
    ),
)
book.validate_for(content)
assert [grade.total for grade in book.grades_for_question("q2")] == [3, 3.5]
```

## File formats and boundaries

[`read_source`](../../src/data/access.py) supports the checked-in
`exam_jsonl_v1` source layout: `source.json` points to `exam.json` and
`answers.jsonl` in the same directory. The existing `task_id` and `title` keys
are accepted on input; normalized JSON uses `exam_id` and `name`. For
programmatic interchange, `DatasetContent.model_dump_json()` produces one
JSON document with schema version 1. It does not produce an approved snapshot.

Save authorized recorded grades separately with `book.model_dump_json()`
and reopen them with `read_grades(path, content)`. Loading the exam never
loads a grade book. Independent benchmark labels, private teacher profiles,
and simulator truth are not `GradeBook` data and belong in the restricted
store. Keep imported labels on their source scale until an adapter explicitly
maps them.

The public CSV/Parquet files are still raw sources; see the
[dataset tutorial](../../datasets/notebook.ipynb) for those formats. The
[raw processor](../../src/data/processing/README.md) converts them into
linked exam drafts and separate source labels. Resolving missing fields,
approving snapshots, authorizing teacher decisions, and resolving runtime
rubrics are separate steps. To extend the schema, add validation and tests
for new fields and version incompatible changes.
