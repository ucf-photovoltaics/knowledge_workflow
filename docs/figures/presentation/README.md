# UCF Knowledge Workflow presentation figures

Four 16:9 figures for research talks, project introductions and architecture discussions.
They use a UCF-inspired black-and-gold palette, large labels and editable vector shapes.
These are conceptual explanations of the implementation, not measured results or observed mappings.

Use **PNG** for immediate insertion into slides, **SVG** for vector editing and **PDF** for print/vector reuse.
Each PNG is 3200 × 1800 pixels; each PDF contains one landscape figure.

| Figure | Suggested use | Downloads |
|---|---|---|
| System architecture | Explain the major system boundaries and shared services | [SVG](system-architecture.svg) · [PNG](system-architecture.png) · [PDF](system-architecture.pdf) |
| Research story | Introduce the purpose of the workflow to a broad audience | [SVG](research-story.svg) · [PNG](research-story.png) · [PDF](research-story.pdf) |
| Cross-domain integration | Explain master mappings and preservation of domain identity | [SVG](cross-domain-integration.svg) · [PNG](cross-domain-integration.png) · [PDF](cross-domain-integration.pdf) |
| Evidence trace | Explain how researchers inspect an assertion and its context | [SVG](evidence-trace.svg) · [PNG](evidence-trace.png) · [PDF](evidence-trace.pdf) |

## System architecture

![Sources, workflow engine, knowledge products and researcher dashboard](system-architecture.svg)

The workflow engine uses fixed Python orchestration. Model services, the ontology store,
provenance and caches support execution. Formal ontologies and literature evidence are distinct products;
cross-domain master mappings are generated from selected formal domain ontologies.
See [implementation architecture](../../architecture.md) for CLI/dashboard process ownership.

## Research story

![Scientific papers become concepts, domain ontologies and connected knowledge](research-story.svg)

The visual sequence summarizes representation changes. The literature branch is retained separately
from formal OWL, and reports can be generated without cross-domain integration.
See [stage contracts](../../README.md#pipeline-contracts).

## Cross-domain integration

![Three illustrative domain ontologies connect to a master mapping layer](cross-domain-integration.svg)

Graph nodes and connections are schematic. The domain names reflect the documented use case;
no displayed edge is a claim about a real saved mapping. Arrows connect formal domain products
to the master mapping layer, routing around the separate literature layers.
See [integration rules](../../stages/6-integrate.md).

## Evidence trace

![A literature claim connects to its quote, paper, canonical concept and retained class](evidence-trace.svg)

This depicts a navigation schema. Evidence completeness varies by item and run;
older reconstructed lineage stays distinct from recorded mappings. A claim is not automatically
an OWL axiom, and a quote match does not establish scientific support.
See [identity and provenance details](../../codebase/data-journey.md).

## Regenerate

Edit `scripts/build-presentation-figures.py`, then run from the repository root:

```powershell
# SVG only: Python standard library
.venv/Scripts/python.exe scripts/build-presentation-figures.py

# SVG, PNG and PDF: existing dashboard environment with PyMuPDF
outputs/dashboard/.venv/Scripts/python.exe scripts/build-presentation-figures.py --export
```

The SVGs use editable text and geometry with no external assets. PNGs are rendered from the
same vector PDFs; regenerate all formats together after editing. Inspect each export for text
fit, readable labels and correct connector routing before using it in a talk.

[Documentation figures and Mermaid sources](../README.md)
