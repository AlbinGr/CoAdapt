# Repository guide v0.0.0

Status: planning and fixture baseline. This guide versions the available repository content. The Python package, CLI, inference gateway, run configuration, and workbench are planned for later milestones.

## Use the synthetic proofs fixture

From the repository root in PowerShell, read the source manifest, the two proof questions, and the authored responses:

```powershell
Get-Content -Raw datasets/synthetic_proofs/source.json | ConvertFrom-Json
Get-Content -Raw datasets/synthetic_proofs/exam.json | ConvertFrom-Json
Get-Content datasets/synthetic_proofs/answers.jsonl | ForEach-Object { $_ | ConvertFrom-Json }
```

Expect source revision `v1`, two questions, and five authored responses. Use the bundle to develop and inspect contracts and fixtures. Import, approval, model grading, and evaluation are specified in the [implementation sequence](../../instructions/PLAN.md#12-implementation-sequence-and-completion-gates).

## View or regenerate architecture diagrams

Open the [component architecture](../../instructions/STRUCTURE.md) for the rendered SVGs and Mermaid sources. To regenerate the SVGs from the repository root in PowerShell, use the existing renderer with Node.js/npm and Chrome or Edge available:

```powershell
.\instructions\docs\diagrams\render.ps1
```

The script uses a pinned Mermaid CLI package and writes SVGs beside the Mermaid sources. Pass `-PreviewDirectory` with an output path to generate PNG previews as well.

## Planned application usage

The [proposed CLI](../../instructions/PLAN.md#11-verification-and-developer-workflow) describes the target uv setup, dataset import, tracked runs, resume, and archive evaluation. Use the [tracker](../../instructions/TODO.md) to see when each capability clears its test gate.
