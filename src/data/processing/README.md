# Process the raw datasets

From the repository root, run:

```sh
uv run --locked coadapt-data process
```

The processor discovers the dataset directories under `datasets/raw/` and uses
each dataset's checked-in `source.json` to find the pinned release and verify
every declared SHA-256. It uses local files only; it does not download or
authorize access. Pass dataset IDs to process a subset. Use private locations
outside the checkout if your data needs them:

```sh
uv run --locked coadapt-data process jorgpt_en mohler
uv run --locked coadapt-data process --raw-root "$COADAPT_HOME/raw" --output-root "$COADAPT_HOME/drafts"
```

An absent dataset isn't part of a default batch. An unknown dataset
directory, a missing file in a present release, or a checksum mismatch is
an error. EngSAF is supported only when the authorized pinned CSVs are
already present. The bundled synthetic exam is not a raw release; read it
directly with [`read_source`](../access.py).

The no-argument batch still processes only `datasets/raw/`. To process the
downloaded archives, name their dataset IDs:

```sh
uv run --locked coadapt-data process asap_2 persuade_2 mohler_v1 mohler_v2
```

These releases are read from `datasets/archives/` by default. With a custom
`--raw-root`, the archive directory defaults to its `archives/` sibling;
use `--archive-root` to override it. See the
[download instructions](../../../datasets/README.md#opt-in-archives).

## What is saved

```text
datasets/processed/<dataset_id>/<source_revision>/
  manifest.json                # Input/output hashes, counts, and IDs requiring review
  dataset.json                 # One draft exam with questions and answers
  restricted/
    references.json            # Source scores, provenance, and feedback by answer ID
```

All files are UTF-8 JSON. The default output is ignored by Git. Each
dataset gets a distinct `exam_id` equal to its `dataset_id`; for example,
`jorgpt_en` and `jorgpt_es` are separate exams. `question_id` links every
answer to its question. Use `answer_id` to join a response to its restricted
reference record and the dataset ID and version to verify the join scope.
Identifiers use upstream keys when available and the pinned file and
record number otherwise. A reference's `source_row` is the one-based record
ordinal in its source file, not a CSV physical line number.
For archive records, `source_file` names the ZIP or TAR.GZ and
`source_member` identifies the inner file. Essay `source_row` is the CSV
record number; for Mohler's text members, it is the physical line number.

The processor writes each complete bundle together. Repeating the same
conversion produces identical bytes and leaves the existing bundle in place.
It refuses to overwrite changed results; use a fresh `--output-root` if
you want an independent conversion.

`dataset.json` follows the [shared exam data model](../README.md) but has
explicit `status: "draft"`. Missing prompts, score maxima, blank responses,
and unavailable splits are `null`. No official rubrics or reference answers
are manufactured. `manifest.json` lists affected question or answer IDs
under `review`. This is **not** an approved grading snapshot, even when a
particular draft has no missing values. Review data-use terms, rubric
coverage, media, and split leakage before using it for grading or experiments.

The restricted file is not a live `GradeBook`: imported scores are source
labels, not teacher decisions from a CoAdapt run. It preserves their field
names and known maxima as well as associated feedback and provenance.
Neither the draft nor its loader includes grades or learner IDs. This does
not anonymize text; keep raw and processed data private and review any
content before sharing it or using remote inference.

## Read an exam and recover the links

```python
from pathlib import Path

from data.processing.records import read_draft, read_references

directory = Path("datasets/processed/jorgpt_en/v3")
draft = read_draft(directory)
questions = {question.question_id: question for question in draft.exam.questions}
answer = draft.answers[0]
question = questions[answer.question_id]

# Only in an authorized evaluation environment:
references = read_references(directory, draft)
source_scores = references.by_answer_id[answer.answer_id].scores
assert references.by_answer_id[answer.answer_id].question_id == question.question_id
```

## Source-specific choices

| Dataset | Mapping and limitations |
| --- | --- |
| ASAG2024 | Groups known questions by exact `(corpus, prompt, reference answer)`. Rows with missing prompts receive distinct unresolved question IDs. Keeps native grades, normalized grades, benchmark weights, and original split names. The normalized label's scale does not supply the question maximum. |
| DigiKlausur | Uses verified question IDs and the published 0–2 categorical scale. The separate `grades.csv` is checksum-verified but stays raw because it cannot be safely joined to individual responses. No split is invented. |
| JorGPT English and Spanish | Uses source question and response IDs within each language and the published 0–10 scale. Both editions use the same deterministic learner-group split, without storing learner IDs in the output. They are paired data, not independent observations; match them using `source_answer_key` in the restricted files. |
| Mohler | Uses the assignment and question parts of the answer ID as the question key. Native rater maxima are 5 or 10 by exercise; the published average stays on its separate 0–5 scale. No split is invented. |
| EngSAF (authorized only) | Groups exact prompt/reference pairs and retains the publisher's mirror splits. Preserves the 0–2 ordinal label, mark scheme, and LLM-generated rationale in restricted records; ordinal labels do not supply exam point maxima or human feedback. |
| HiTZ SciArgEU | Uses individual source item and response IDs. Preserves original Basque rubric levels in `official_rules`: the target is the source rubric ID, and parameters carry the level label, ordinal rank, and any coding guidance. Instructor labels, selected ranks and rubric-specific rank maxima, comments, and assessment metadata stay in restricted references. Point maxima, reference answers, and splits are unset. |
| ASAP 2.0 | Reads both ZIPs in place with the author's public test ZIP password. Joins assignment text by `prompt_name` to recover `NA` placeholders. `source_material` is `ZIP filename:PDF member` in the original archive. Preserves 1–6 holistic labels and test partitions in restricted references. The pinned files contain 24,728 essays across seven prompts. |
| PERSUADE 2.0 | Reads the train CSV and encrypted test ZIP, groups discourse rows by essay ID within each split, and preserves the first source spelling when repeated text only differs in whitespace. Keeps 25,995 essay records across 15 prompts; the two text variants of one shared train/test ID remain unassigned. Source readings are named in `source_material` when provided; the reading text is not bundled. Discourse annotations and demographic columns stay raw. |
| Mohler v1.0 | Reads the three assignment members in the TAR.GZ, keeps prompt, reference answer and published average (0–5), and omits learner codes. No split is invented. |
| Mohler v2.0 | Joins responses and all three score files by line position, with separate native and average scales as in `mohler`. Includes all 87 question IDs; restricted `excluded_from_published_subset` identifies the six marked by the authors. Non-UTF-8 response lines use a lossless Latin-1 decode flagged in restricted metadata. No split is invented. |

Essay training and test releases map to `development` and `held_out`.
Neither essay draft imports demographic fields or replaces the published
scoring rubric with generated rules. Review the original rubric files and
source readings before use. ASAP and PERSUADE share essay IDs across releases;
do not pool or benchmark against both without an explicit cross-corpus
deduplication policy. The three Mohler drafts also overlap.

For SciArgEU, an image-dependent draft question has an `image_file` giving
the basename of a verified asset under
`raw/<dataset_id>/<source_revision>/`. Files declared as `"role": "asset"` in
the source manifest are verified but not read as response rows. Keep the
raw release alongside the draft, and supply the figures (or approved
equivalent descriptions) before grading those items.

For ASAG2024 and EngSAF, training maps to `development` and both validation
and test map to `held_out`. Original names remain in restricted provenance.
These are translations of source splits, not a guarantee of a leakage-free
study split. ASAG2024 also overlaps standalone corpora such as DigiKlausur
and Mohler. See the [dataset guide](../../../datasets/README.md) for access
and source details.
