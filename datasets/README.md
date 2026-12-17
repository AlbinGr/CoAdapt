# CoAdapt datasets

Each dataset directory has a `source.json` with the exact release, filenames,
and (for external files) SHA-256 digests. The downloader does not normalize the
data, create grading rubrics, or approve a snapshot for use.

See the [dataset summary](SUMMARY.md) for question and answer counts,
reference-answer coverage, and human grading availability.

## Download and verify

From the repository root, using the project's pinned Python through `uv`:

```sh
umask 077
uv run --locked --no-sync python datasets/download.py
```

The default batch downloads the six public short-answer releases to
`datasets/raw/<dataset_id>/<source_revision>/` (ignored by Git), checks that the bundled
synthetic files exist, and skips EngSAF and the opt-in archives. The downloader verifies
every new file before saving it and re-verifies existing files on subsequent
runs. If a cached file fails verification, review the path, remove the bad copy
and rerun. Do not overwrite a manifest digest to accept different bytes.

Pass one or more dataset IDs to select a subset:

```sh
uv run --locked --no-sync python datasets/download.py jorgpt_en mohler sciarg_eu
```

Set `COADAPT_HOME` or pass `--data-home` to save under a different data root
with the same `raw/` and `archives/` layouts. Use a private
external data home if the repository is synchronized or the access terms
require it. Existing downloads at the old location are not moved.

Public access does not imply permission to redistribute data or send student
answers to inference services. Review the original usage terms before using
real submissions. Treat raw responses, learner IDs, labels, and scored
feedback as restricted; keep labels and learner IDs out of grading prompts.

### Opt-in archives

```sh
uv run --locked --no-sync python datasets/download.py asap_2 persuade_2 mohler_v1 mohler_v2
```

These files go to `datasets/archives/<dataset_id>/<source_revision>/`, not
`datasets/raw/`. Both locations are ignored by Git. Archives download and
verify on explicit selection only. The official PERSUADE download is about
631 MB. Normalize all four archives by naming them explicitly:

```sh
uv run --locked coadapt-data process asap_2 persuade_2 mohler_v1 mohler_v2
```

The resulting drafts are under `datasets/processed/`. They are not approved
benchmarks. Do not pool the essay corpora or treat the three Mohler editions
as independent datasets without checking overlap.

To register another download-only release, add a manifest like
[ASAP 2.0's](asap_2/source.json), with `source_kind: "archive"`, a pinned
revision and HTTPS URLs, and the SHA-256 of each exact file. For an
authorized local release with known checksums, use `null` URLs and supply
the files with `--files`. Do not use an archive manifest to bypass access
terms or to treat an unreviewed release as an exam draft.

## File readers

For a runnable walkthrough of every dataset, open the [dataset tutorial notebook](notebook.ipynb).
For the shared Python models and the inspection command, see the
[exam data schema guide](../instructions/docs/data-schema-v1.md).
To convert downloaded releases into exam drafts, see the
[processing guide](../src/data/processing/README.md).

The examples below use `path` for a file in the dataset's pinned raw directory.
For CSV use `DictReader` so IDs (including leading zeroes) remain strings.
Read the named columns rather than splitting lines manually.

```python
import csv

with path.open(encoding="utf-8-sig", newline="") as stream:
    for row in csv.DictReader(stream):
        ...  # Use the dataset's fields listed below.
```

For Parquet, use the project's locked PyArrow dependency. If it isn't
installed, run `uv sync --locked --no-install-project`. Run the reader with
`uv run --locked --no-sync python`, then use:

```python
from pyarrow.parquet import ParquetFile

with ParquetFile(path) as parquet:
    print(parquet.schema_arrow.names)
    for batch in parquet.iter_batches():
        for row in batch.to_pylist():
            ...  # Use the dataset's fields listed below.
```

## ASAG2024 (`asag2024`)

[Manifest](asag2024/source.json) · [Dataset card and original sources](https://huggingface.co/datasets/Meyerger/ASAG2024)

A benchmark assembled from seven short-answer corpora. Read `train.parquet`,
`validation.parquet`, and `test.parquet` separately (15,190, 1,899, and 1,899
rows). The prompt, response, and reference are `question`, `provided_answer`,
and `reference_answer`. `grade`, `normalized_grade`, and `weight` carry label
and benchmark information. Keep `data_source` when grouping records: `index`
is not a verified global ID. Some rows have missing prompts or refer to
unbundled images. The original corpora's terms apply. Do not treat overlapping
Mohler and DigiKlausur subsets as independent observations.

## DigiKlausur (`digiklausur`)

[Manifest](digiklausur/source.json) · [Upstream release](https://github.com/DigiKlausur/ASAG-Dataset)

German exam responses. Read `asag_dataset.csv` as 646 response rows across 17
questions: `question_id`, `question`, `student_answer`, `ref_answer`, and
`grades_round` (0–2). Some responses are blank. The export also includes
derived NLP fields that are not needed to read the original answers.
Read `grades.csv` separately as a matrix with questions on rows and learner
codes on columns; there is no verified key for joining learners to the flat
response export. The upstream repository uses MPL-2.0; verify its applicability
to the responses before redistributing them.

## EngSAF (`engsaf`)

[Manifest](engsaf/source.json) · [Original authors' access terms](https://github.com/dishankaggarwal/EngSAF#engsaf-dataset-access)

English short answers with ordinal labels (`score`, 0–2) and LLM-generated
feedback (`rationale`). The pinned mirror format also has `question`,
`student_answer`, `reference_answer`, and `mark_scheme`. Read `train.csv`,
`validation.csv`, and `test.csv` separately (4,735, 338, and 506 rows in the
pinned version). The mirror omits stable upstream question and learner IDs
and uses rebuilt splits. Its rationale is not human feedback.

Obtain permission through the authors and confirm that the pinned
mirror-format files are authorized for your use. Only supply files matching
the manifest; a different authorized export needs its own manifest and
reader review.

```sh
uv run --locked --no-sync python datasets/download.py engsaf \
  --data-home "$HOME/.local/share/coadapt" --files /path/to/authorized/files
uv run --locked coadapt-data process engsaf --raw-root "$HOME/.local/share/coadapt/raw" \
  --output-root "$HOME/.local/share/coadapt/processed"
```

## JorGPT English (`jorgpt_en`)

[Manifest](jorgpt_en/source.json) · [Zenodo v3, CC BY 4.0](https://zenodo.org/records/18981627)

Read `dataset_en.csv` for English translations of the Spanish exam data:
3,041 rows across 50 questions and 79 learners. Use `entry_id` for the response,
`question_id` for the question, and `student_anom_id` for learner grouping.
Read `question_text`, `student_answer`, and `ideal_answer` as text. The
0–10 `teacher_grade` and `teacher_feedback` are human annotations, separate
from model and judge grades. Some answers and correction timestamps are blank.

## JorGPT Spanish (`jorgpt_es`)

[Manifest](jorgpt_es/source.json) · [Zenodo v3, CC BY 4.0](https://zenodo.org/records/18981627)

Read `dataset_es.csv` for the original Spanish text and annotations. It has the
same columns, 0–10 scale, and response, question, and learner keys as the
English file. Use `entry_id` to match translations and preserve the same
learner split across languages. Do not count the translation as a separate
response or place it in a different split.

## Mohler open-ended (`mohler`)

[Manifest](mohler/source.json) · [Mirror and scoring definitions](https://huggingface.co/datasets/nkazi/MohlerASAG)

Read `raw-oe-00001.parquet` for 2,273 open-ended responses. The columns
`question`, `instructor_answer`, and `student_answer` contain the grading
texts. The `id` format is `EXX.QXX.AXX`; the first two parts identify the
question, while the third does not identify a learner across questions.
`score_grader_1` and `score_grader_2` use 0–5 for E01–E10 and 0–10 for E11–E12;
`score_avg` uses 0–5 throughout. The mirror lists CC BY 4.0; check the original
data terms as well before redistribution.

## HiTZ SciArgEU (`sciarg_eu`)

[Manifest](sciarg_eu/source.json) · [Pinned SciArgEU release by HiTZ / CRITICS](https://huggingface.co/datasets/HiTZ/critics_science_assessments/tree/26cc687d930be6e1f70fdec5d7f7b696466209ff) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Read `sciarg_eu_all.jsonl` one object per line with `json.loads`. It holds
1,463 original Basque responses to nine items across sound (897 responses),
biodiversity (191), and Txikipedia (375). Use `response_id` for the response,
`question_id` for the prompt, and `rubric_id` to interpret the instructor
`label`. `question_group_id` may group different prompts that share a rubric;
it is not an item ID. The upstream per-topic and per-question files are views
of the same data; don't concatenate them with the combined file.

Read `question`, `student_answer`, and `rubric` for the original grading
texts. Each rubric level has a description and a higher-is-better
`ordinal_rank`; maxima are 4, 5, or 9 depending on the rubric. These aren't
exam points. Some records also include an `instructor_comment`, which stays
with the restricted label. Where `requires_image` is true, join
`Path(row["image_path"]).name` to the downloaded JSONL's parent directory.
Both PNGs are stored there. The release has no learner IDs, independent
test split, reference solutions, or translations. Use the Basque originals
locally; an English benchmark needs a separately reviewed translation.

## Synthetic proofs (`synthetic_proofs`)

[Manifest](synthetic_proofs/source.json) · [Exam](synthetic_proofs/exam.json) · [Answers](synthetic_proofs/answers.jsonl)

This bundled development fixture has two proof questions and five authored
answers, with no student submissions. Read `exam.json` with `json.load` for
the questions, score maxima, reference answers, and rubric rules. Read
`answers.jsonl` one line at a time with `json.loads`; join answers to the exam
on `question_id`. The answer records include `answer_id`, `text`, and `split`.
No download is needed.

## ASAP 2.0 essays (`asap_2`)

[Manifest](asap_2/source.json) · [Official release and test ZIP instructions](https://github.com/scrosseye/ASAP_2.0/tree/060ab225ca0984c0bf43ff222bf6bb2bc6195b6f)

The pinned CC BY 4.0 files contain **24,728** source-based persuasive essays
over seven prompts (17,307 train and 7,421 test); the upstream README reports
24,278. Read the training CSV inside `ASAP_2_Final_github_train.zip`
with `zipfile.ZipFile.open`, `io.TextIOWrapper`, and `csv.DictReader`. Use
`essay_id`, `prompt_name`, `full_text`, and the human `score`. The test CSV
is in a separate encrypted ZIP; use an archive tool that supports the
encryption and the password published in the release instructions. The
source-text ZIP supplies the readings as PDFs, and the DOCX supplies the
rubric. The processor opens both CSVs without extracting them, links each
prompt to its PDF, and omits demographics. It retains the scores and test
partition only in restricted references.

## Official PERSUADE 2.0 essays (`persuade_2`)

[Manifest](persuade_2/source.json) · [Official release and test ZIP instructions](https://github.com/scrosseye/persuade_corpus_2.0/tree/5bdbad1175d1d5adec082b3f1c4e3ce37b7bd1bf)

The CC BY 4.0 corpus reports over 25,000 essays across 15 prompts. Stream
`persuade_corpus_2.0_train.csv` with `csv.DictReader`; it is about 617 MB.
Rows describe discourse elements and may repeat the full essay and its
holistic score. Group by `essay_id`, and use `discourse_id` and the span
offsets for element annotations. `full_text`, `holistic_essay_score`,
`discourse_type`, and `discourse_effectiveness` provide the grading data.
The encrypted test ZIP and three rubric PDFs are separate files. The
authors publish the test ZIP instructions on the release page. Keep
demographic fields private. The draft keeps essay-level scores, not discourse
annotations. It keeps both versions of one essay ID that has different text
in train and test, but leaves both unassigned to a benchmark split. Do not
assume PERSUADE and ASAP essays are independent; many records overlap. This
is the author release, not an import of the unverified Kaggle mirror.

## Original Mohler releases (`mohler_v1`, `mohler_v2`)

[v1.0 manifest](mohler_v1/source.json) · [v2.0 manifest](mohler_v2/source.json) · [Authors' download page](https://web.eecs.umich.edu/~mihalcea/downloads.html#saga)

These releases produce separate draft IDs, but overlap each other and the
existing `mohler` draft:

- **v1.0:** Open the TAR.GZ with `tarfile.open(..., "r:gz")` and read the
  `assign1.txt`–`assign3.txt` members. Within each question block, the
  prompt and instructor answer precede response lines with an averaged
  0–5 grade and a pseudonymous learner code. The archive contains 630 response
  rows for 21 questions.
- **v2.0:** Open the ZIP with `zipfile.ZipFile`. Read the archive README
  and `data/docs/files` for the question roster. Join `data/raw/<question_id>`
  and `data/scores/<question_id>/{ave,other,me}` by line position within each
  question, not across questions. `ave` always uses 0–5; the two original
  rater files can use 0–10 on exam responses. The 81-item open-ended
  subset corresponds to the existing `mohler` adapter. The v2 archive
  processor keeps all 87 listed questions and flags the six that the
  authors omitted from their published experiments.

The original archives request citation but do not state explicit reuse
terms. Keep them local and confirm rights before redistribution or inference.

## AP Central past exams

There is no bulk download or linked release to register. To add AP material,
select a course and exam year from the [official index](https://apcentral.collegeboard.org/courses/past-exam-questions),
confirm reuse terms for questions, figures, and student samples, then
record the exact PDFs and match each sample and rubric to its question
before writing an importer. See the [audit](.ressources/dataset-audit.md#new-candidates).

## Request-only research candidate

The [Luxembourg medical short-answer study](https://link.springer.com/article/10.1186/s12909-024-06026-5)
requires a request to the corresponding author. There is no pinned export, so
it is not in the downloader. See the [source audit](.ressources/dataset-audit.md)
for the reported fields and the information to request.
