# UCF Knowledge Workflow pipeline source

![High-level UCF Knowledge Workflow architecture](../docs/figures/presentation/system-architecture.svg)

[Presentation formats and captions](../docs/figures/presentation/README.md).

![Pipeline implementation boundaries](../docs/figures/architecture.svg)

`run.py` owns CLI orchestration and stage order. `agents/` implements extraction,
normalization, placement, enrichment, interoperability and cross-domain integration.
`tools/` supplies parsing, retrieval, model execution, evidence handling and RDF export.
`resources/prompts/` and `resources/schemas/` are model-facing contracts.
`figures.py` and `report.py` turn saved run data into figures and reports.

```mermaid
flowchart TD
    CLI["run.py: CLI and stage order"] --> Agents["agents/: stage implementations"]
    Contracts["resources/: prompts and JSON schemas"] --> Agents
    Agents --> Tools["tools/: model, retrieval, evidence and RDF"]
    Tools --> Artifacts["Saved run artifacts and manifests"]
    Artifacts --> Reports["figures.py and report.py"]
```

See [architecture and ownership](../docs/architecture.md),
[stage contracts](../docs/README.md#pipeline-contracts) and the
[module inventory](../docs/codebase/modules.md) before changing execution behavior.
