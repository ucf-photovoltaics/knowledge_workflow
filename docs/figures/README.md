# UCF Knowledge Workflow visual guide

[Presentation-ready gallery](presentation/README.md): four 16:9 black-and-gold figures with SVG, PNG and PDF downloads.

These diagrams explain software and information flow. They contain no measured research results.
Teal identifies acquisition or entry, purple transformation, amber assessment or export,
and green saved products or exploration. Numbered panels give reading order; arrows show
the main route, not every dependency. Captions retain the important boundary conditions.

| Figure | Purpose | Implementation / contract |
|---|---|---|
| [Workflow](workflow.svg) · [Mermaid](workflow.mmd) | Literature to connected knowledge | [Stage contracts](../README.md#pipeline-contracts), `src/run.py` |
| [Architecture](architecture.svg) · [Mermaid](architecture.mmd) | Entry points and execution boundaries | [Architecture](../architecture.md), `dpv_dashboard/worker.py` |
| [Lineage](lineage.svg) · [Mermaid](lineage.mmd) | Paper-local IDs, canonical concepts and class IRIs | [Information journey](../codebase/data-journey.md) |
| [Dashboard](dashboard.svg) · [Mermaid](dashboard.mmd) | Researcher navigation through saved results | [Dashboard guide](../../dpv_dashboard/README.md) |
| [Operations](operations.svg) · [Mermaid](operations.mmd) | Execution, status and reporting | [Reporting](../stages/7-reporting.md), [Slurm accounting](../slurm-metrics.md) |

## Workflow

![Four phases from scientific literature to connected knowledge](workflow.svg)

## Architecture

![Entry points, execution, shared tools and saved products](architecture.svg)

## Evidence lineage

![Identity trace from paper records to cross-domain mappings](lineage.svg)

## Dashboard

![Researcher path from context selection to evidence and exploration](dashboard.svg)

## Operations

![Execution and reporting with explicit status and missing-data boundaries](operations.svg)

## Edit and regenerate

Edit the figure specifications in `scripts/build-doc-figures.py`, then run from the repository root:

```powershell
.venv/Scripts/python.exe scripts/build-doc-figures.py
```

The standard-library generator writes both SVG and Mermaid from the same panel text.
SVGs use real text, accessible titles/descriptions, a light background and no external assets.
They work in repository Markdown and the dashboard documentation library without a Mermaid runtime.
The `.mmd` files are editable Mermaid companions; the SVG layout is generated directly, not by Mermaid.
Detailed stage and branching diagrams remain embedded beside their contracts.

When changing behavior, update the owning contract first and check each affected figure and caption.
Keep measured plots in the existing `src/figures.py` reporting system, with their saved CSV data,
workflow revision, run selection and missing-counter coverage. Do not turn illustrative diagrams
into evidence of ontology correctness or successful execution.
