# CoAdapt data package

This package is the shared Python interface for reading an exam, looking up
answers, and checking recorded grades. It uses Pydantic for validation,
JSON/JSON Lines for storage, and flat summary rows for tables and notebooks.
It does not download datasets, call a model, or authorize grades.

## Where to start

| File | Responsibility |
| --- | --- |
| [models.py](models.py) | Exam, question, answer, official rubric, and one-answer grading input models. |
| [access.py](access.py) | Read a source bundle, look up records by ID, and make question summaries. |
| [grading.py](grading.py) | Store and validate a separate grade book for one teacher and run. |
| [prompts.py](prompts.py) | Validate grading prompt inputs and proposals, and generate their JSON Schemas. |
| [prompt_config.py](prompt_config.py) | Load the YAML selections, resolve versioned prompt data, and render messages. |
| [processing/](processing/README.md) | Convert pinned raw releases into versioned drafts and restricted reference records. |
| [__main__.py](__main__.py) | Inspect a local dataset or export JSON Schema from the terminal. |
| [__init__.py](__init__.py) | Package entry point for imports as `data`; import APIs from the modules above. |

See the [versioned schema guide](../../instructions/docs/data-schema-v1.md)
for the relationship diagram and a complete synthetic grade-book example.

## Quick start

Run from the repository root. The bundled synthetic exam works offline
once the locked dependencies are installed; no dataset download is needed.

```sh
uv sync --locked --inexact
uv run --locked coadapt-data inspect datasets/synthetic_proofs/source.json
uv run --locked coadapt-data inspect datasets/synthetic_proofs/source.json --question q2 --format json
uv run --locked coadapt-data schema dataset
uv run --locked coadapt-data schema grades
```

The bundled exam has two questions, two development answers for `q1` and
three for `q2`, and no supplied grade book. The `grades` column is `-` in
the table or `null` in JSON in that case. Use `--grades PATH` to inspect
counts from a separate authorized grade book; a count of `0` then means
that the supplied book has no records for that question. `--question`
filters the report, not the validation: the entire source and any supplied
grade book must still be valid. The report does not print answer text,
reference solutions, or grade rationales.

## Preview the plain grading request

The [base config](configs/base_config.yaml) points to the full processed
JorGPT English v3 exam, including its exercises, reference solutions, and
submissions. It selects a prompt pair and a generic partial-credit rubric,
but no default answer. The optional `reference_grades` path points to
separate restricted reference records, including teacher grades; the grading
request loader does not read them or include them in prompts.

Select an answer explicitly to preview one request from the base config:

```sh
uv run --locked coadapt-data grading-request --set answer_id=a-84328cf14c2d7ce5c7b7c05c
uv run --locked coadapt-data grading-request --config src/data/configs/official_only.yaml
```

Use repeatable `--set KEY=VALUE` options for any configuration field. Dotted
keys such as `system_prompt.version` select nested values. Values use YAML
syntax, including `true`, `null`, and lists such as `[]`. Relative paths
resolve from the selected YAML file. The command prints the resolved config,
context, and messages locally and includes the selected answer text.

Use `coadapt-data grade` with an inference profile to submit the request and
validate the model's grade proposal. [Assistant grading guide](../assistant/README.md)

## How the records fit together

`DatasetContent` identifies a dataset by `(dataset_id, version)`. It
contains one `Exam` with an ordered list of questions and a separate list
of `Answer` records. `question_id` links each answer to its question;
`answer_id` identifies the submission. IDs are scoped to their dataset
version, not globally unique. A derived answer may specify
`parent_answer_id`; the parent must exist in the same question and split,
and parent chains must not form cycles.

Each question has a prompt, a positive maximum score, and an optional
reference answer. Shared instructions, official rules, and criteria
live on the exam; question-specific versions live on the question. The
same criterion ID can appear in both places: the question definition
takes precedence. `Rule.target_key` identifies what a rule is about, but
this package does not resolve competing rules. `PromptRef` records the
ID and version of a runtime template, not its text. Missing optional text
can be `null`; unused collections can be empty.

A `GradeBook` refers to the same dataset ID and version and adds a run ID
and teacher ID. Each `Grade` links a case to both `answer_id` and
`question_id`; the two must agree. The assistant opening grade, teacher
opening grade, and teacher final grade are distinct records. A final grade
must reference a teacher decision, but this package does not verify
whether that decision was authorized. Do not create a zero score to stand
in for a missing stage. Totals and optional criterion scores are validated
against their respective point caps; criterion scores do not recompute the
total.

## Source files and Python access

The supported source format is `exam_jsonl_v1`:

```text
source.json    # Dataset ID, source revision, and two local payload filenames
exam.json      # One exam with nested questions and official rubric content
answers.jsonl  # One answer object per nonblank line
```

The manifest and payload filenames are shown in the
[synthetic source](../../datasets/synthetic_proofs/source.json). Both payloads
must be next to the manifest. The exam reader accepts the old `task_id` and
`title` keys; normalized output uses `exam_id` and `name`. Validation
errors point to the relevant file, including the line number for an invalid
JSONL row. Reading a source validates its data but does not approve the
source or verify a publication manifest.

```python
from pathlib import Path

from data.access import DatasetView, read_source
from data.models import DatasetContent

content = read_source(Path("datasets/synthetic_proofs/source.json"))
view = DatasetView(content)

question = view.question("q2")
submissions = view.answers_for_question(question.question_id)
request = view.learner_input(submissions[0].answer_id)
rows = view.question_rows()  # list of dictionaries for a table or DataFrame

assert request.question.question_id == "q2"
assert len(submissions) == 3
assert DatasetContent.model_validate_json(content.model_dump_json()) == content
```

The view indexes questions and answers by ID. A missing ID raises
`KeyError`; a known question with no submissions returns an empty tuple.
Use `learner_input()` for model-facing code: it selects one answer and
official grading context, without split tags, audit references, other
answers, recorded grades, or private rules. It does **not** anonymize
free text. Handle real submissions and archives only in an authorized
environment.

Use `read_grades(path, content)` to read and validate a local grade book.
When constructing a book directly or reading it with Pydantic, call
`book.validate_for(content)` to check links and score bounds that require
the exam. Never add benchmark labels, simulator truth, or private teacher
profiles to the exam or grade book; those are separate research data.

## Extending and testing the package

- Keep reusable validation in the models and keep the CLI focused on input
  parsing and output formatting. Put raw CSV/Parquet readers outside the
  shared schema; see the [dataset notebook](../../datasets/notebook.ipynb).
- The exported JSON Schema describes the document shape. Python validators
  also check relationships that the shape alone cannot express, such as
  whether a grade fits the linked question's maximum score.
- Keep canonical keys stable. Add tests for new cross-record rules and
  version incompatible format changes. Treat validated records as data to
  round-trip and revalidate, not as objects to edit in place.

```sh
uv run --locked python -m unittest discover -s tests -p test_data_schema.py
```
