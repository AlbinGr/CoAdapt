# Repository guide v0.0.2

S03 adds source downloads, dataset normalization, and draft review. The [v0.0.1 guide](../v0.0.1/README.md) describes the grading contracts used when approving a draft.

## Download and normalize the public sources

From the repository root in PowerShell:

```powershell
$dataHome = Join-Path $env:LOCALAPPDATA 'coadapt/hasler'
uv sync --locked
uv run --locked coadapt data --home $dataHome batch
```

The batch covers JorGPT English and Spanish, ASAG2024, Mohler open-ended, DigiKlausur, and the synthetic proofs fixture. Transfers and parsing show progress in a terminal. Raw files are saved by source revision and checked against the pinned SHA-256 hashes. A repeat import reuses the draft so that your edits are preserved.

Keep the data home outside the repository and OneDrive, as in the example above. If it points at the repository root, Git ignores raw downloads, drafts, restricted files, and generated dataset snapshots. Source manifests and the bundled synthetic proofs fixture remain trackable.

If the existing Windows environment is locked or uv reports a cloud sync error, use a separate local environment in the current PowerShell session. Keep this setting for subsequent commands in that session.

```powershell
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:LOCALAPPDATA 'coadapt-envs/hasler-data-002'
$env:UV_LINK_MODE = 'copy'
uv sync --locked
```

Use `download` for retrieval alone or `import` to prepare an individual draft.

```powershell
uv run --locked coadapt data --home $dataHome download --source datasets/jorgpt_en/source.json
uv run --locked coadapt data --home $dataHome import --source datasets/jorgpt_en/source.json
```

The EngSAF adapter accepts the three pinned CSV files from an authorized local directory using `import --source datasets/engsaf/source.json --files <directory>`. Field mappings, access requirements, and scoring scales are documented in the [source audit](../../ressources/dataset-audit.md).

## Review and approve a draft

Under `drafts/<dataset_id>/<source_revision>/`, edit `exam.json` and `answers.jsonl` to fill missing values when the original materials or reviewer decisions are available. `review.jsonl` lists affected IDs and fields. Missing text, rubrics, or scores stay `null` where unknown. `reference_answer` is optional. `split` stays `null` where a split policy has yet to be selected. Evaluation grades and feedback live under `restricted/evaluation/`.

```powershell
$draft = Join-Path $dataHome 'drafts/synthetic_proofs/v1'
uv run --locked coadapt data --home $dataHome check --draft $draft
uv run --locked coadapt data --home $dataHome approve --draft $draft --version v1 --reviewer 'Reviewer name'
```

Approval checks required fields, rejects dangling references and invalid contracts, and publishes a hashed snapshot under `datasets/<dataset_id>/<version>/`. Choose a new version for revisions. Use `--rights` when approving external data to record the data-use approval reference. The existing synthetic v1 snapshot can be reused when already approved.

Run the offline checks with `uv run --locked python -m unittest discover -s tests -v`.
