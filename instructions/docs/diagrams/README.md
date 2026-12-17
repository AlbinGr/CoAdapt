# Architecture diagrams

These views describe components used in the later interactive grading and evaluation stages. The [implementation plan](../../PLAN.md#build-order) gives the build order, and the [workflow guide](../workflows.md) defines the grading and review rules.

| View | Files |
| --- | --- |
| Independent graders and visible teacher dialogue | [SVG](01-modules.svg) · [Mermaid](01-modules.mmd) |
| Case routing, historical replay, and separate rule approval | [SVG](02-workflow.svg) · [Mermaid](02-workflow.mmd) |
| Optional local authoring and scoped inference | [SVG](03-services.svg) · [Mermaid](03-services.mmd) |
| Experiment records and post-run evaluation | [SVG](04-experiments.svg) · [Mermaid](04-experiments.mmd) |

## Regenerate SVGs

Edit the corresponding `.mmd` file, then run the [Bash renderer](render.sh) or [PowerShell renderer](render.ps1) from the repository root. The scripts use Node.js 22.13 or newer, npm, and an installed Chrome, Chromium, or Edge browser.

```sh
bash instructions/docs/diagrams/render.sh
```

```powershell
.\instructions\docs\diagrams\render.ps1
```

Supply `BROWSER_PATH` for Bash or `-BrowserPath` for PowerShell if the browser needs an explicit path. To create optional PNG previews, pass an output directory to the Bash script or use `-PreviewDirectory` with PowerShell.
