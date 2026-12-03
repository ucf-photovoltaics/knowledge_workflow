"""Build the repository's editable documentation diagrams and portable SVG figures.

Author: Brent Thompson <brent.thompson@ucf.edu>
Uses only the standard library; never reads scientific outputs or private settings.
"""
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'figures'
COLORS = ('#167d9a', '#6554a4', '#a66512', '#18765c')
FIGURES = {
    'workflow': (
        'From scientific papers to connected knowledge',
        'UCF Knowledge Workflow / fixed Python orchestration / evidence retained across stages',
        [
            ('Acquire & extract', 'Zotero collections + PDFs', 'Concepts, claims, measurements', 'Paper records + quote status'),
            ('Normalize & place', 'Canonical vocabulary + lineage', 'BFO / CCO parent candidates', 'Domain-scoped class identities'),
            ('Enrich & export', 'Definitions + external mappings', 'Formal OWL and literature RDF', 'Separate layers + quality reports'),
            ('Connect & explore', 'Cross-domain formal integration', 'Dashboard evidence navigation', 'Reports + data-backed figures'),
        ],
        'Integration combines selected formal domain graphs. Literature layers remain separately traceable.',
    ),
    'architecture': (
        'Entry points, execution and saved artifacts',
        'UCF Knowledge Workflow / implementation boundaries',
        [
            ('Entry points', 'CLI: python -m src.run', 'Dashboard: start-dashboard.ps1', 'Sweeps: local / Slurm scripts'),
            ('Execution', 'CLI: fixed stage orchestration', 'Dashboard: supervised worker', 'Agents use prompts + schemas'),
            ('Shared capabilities', 'Model calls + retrieval + store', 'PDF parsing + evidence checks', 'OWL export + quality assessment'),
            ('Saved products', 'Run artifacts + manifests', 'Formal RDF + literature RDF', 'Reports, figures + review flags'),
        ],
        'Dashboard monitoring reads existing outputs; it does not adopt externally launched processes.',
    ),
    'lineage': (
        'Follow an identity without losing its evidence',
        'UCF Knowledge Workflow / conceptual identity trace / not a scientific result',
        [
            ('Paper-local record', 'Identity: paper + original ID', 'Original label + source quote', 'Claim, measurement, figure IDs'),
            ('Canonical concept', 'Identity: canonical concept ID', 'concept_lineage.json mappings', 'Paper support + label sources'),
            ('Formal class', 'Identity: domain-scoped IRI', 'Placement + enrichment records', 'Some concepts are excluded'),
            ('Cross-domain mapping', 'Identity: source run + class IRI', 'Selected formal domain graphs', 'Mapping decisions + bridge sets'),
        ],
        'Older label-based reconstructions are candidates, not exact lineage. A quote match is not expert approval.',
    ),
    'dashboard': (
        'A researcher path through saved knowledge',
        'UCF DPV dashboard / navigation guide',
        [
            ('Choose context', 'Project + domain + attempt', 'Or monitor existing outputs', 'Keep source-run scope visible'),
            ('Inspect stage results', 'Claims, vocabulary, placement', 'Definitions + mapping decisions', 'Review priorities + coverage'),
            ('Follow the evidence', 'Concept to paper and quote', 'Figure crop with page context', 'Recorded / ambiguous links'),
            ('Explore & communicate', 'Search + WebVOWL + cited chat', 'Reports + figure downloads', 'Inspect incomplete assessments'),
        ],
        'Reading saved results does not regenerate a corpus. Execution controls belong to dashboard-owned jobs.',
    ),
    'operations': (
        'Run, resume and report with explicit status',
        'UCF Knowledge Workflow / local and cluster operations',
        [
            ('Select execution', 'Single-domain CLI commands', 'Local cumulative sweep', 'Slurm sweep / model comparison'),
            ('Persist progress', 'Run IDs + immutable attempts', 'Stage manifests + call ledgers', 'Caches scoped by input/settings'),
            ('Inspect outcomes', 'Completed / partial / failed', 'Missing tools: incomplete', 'Findings retain review status'),
            ('Build reports', 'Selected completed domain runs', 'Eligible selected integrations', 'CSV-backed plots + coverage'),
        ],
        'Missing measurements stay unavailable. Tool completion and structural checks do not establish scientific validity.',
    ),
}


def render(name, figure):
    """Render four ordered panels, rejecting malformed figure specifications."""
    title, subtitle, cards, note = figure
    if len(cards) != 4 or any(len(card) != 4 for card in cards):
        raise ValueError(f'{name}: expected four cards, each with a title and three details.')
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="440" viewBox="0 0 1440 440" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle + ". " + note)}</desc>',
        '<rect width="1440" height="440" rx="18" fill="#f5f7fa"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
        '<text x="40" y="47" font-size="14" font-weight="700" letter-spacing="2" fill="#596579">UCF / KNOWLEDGE WORKFLOW</text>',
        f'<text x="40" y="90" font-size="32" font-weight="700" fill="#14283f">{escape(title)}</text>',
        f'<text x="40" y="121" font-size="17" fill="#596579">{escape(subtitle)}</text>',
    ]
    mermaid = ['flowchart LR']
    for i, card in enumerate(cards):
        x, color = 40 + i * 350, COLORS[i]
        svg += [f'<rect x="{x}" y="160" width="310" height="190" rx="12" fill="white" stroke="#d6dfe8"/>',
                f'<rect x="{x}" y="160" width="310" height="6" rx="3" fill="{color}"/>',
                f'<text x="{x + 20}" y="199" font-size="14" font-weight="700" fill="{color}">0{i + 1}</text>',
                f'<text x="{x + 20}" y="230" font-size="22" font-weight="700" fill="#14283f">{escape(card[0])}</text>']
        for j, line in enumerate(card[1:]):
            svg.append(f'<text x="{x + 20}" y="{263 + j * 28}" font-size="16" fill="#45556b">{escape(line)}</text>')
        if i < 3:
            svg.append(f'<path d="M {x + 319} 255 h 22 m -7 -6 l 7 6 -7 6" fill="none" stroke="#718096" stroke-width="2"/>')
        label = '<br/>'.join(escape(line, quote=True) for line in card)
        mermaid += [f'    N{i}["{label}"]', f'    style N{i} fill:#ffffff,stroke:{color},stroke-width:2px,color:#14283f']
    mermaid.append('    N0 --> N1 --> N2 --> N3')
    svg += [f'<text x="40" y="397" font-size="17" fill="#45556b">{escape(note)}</text>', '</g></svg>']
    return '\n'.join(svg) + '\n', '\n'.join(mermaid) + '\n'


def main():
    """Write only the documented SVG and Mermaid assets under docs/figures/."""
    OUT.mkdir(parents=True, exist_ok=True)
    for name, figure in FIGURES.items():
        svg, mermaid = render(name, figure)
        (OUT / f'{name}.svg').write_text(svg, encoding='utf-8')
        (OUT / f'{name}.mmd').write_text(mermaid, encoding='utf-8')
    print(f'Built {len(FIGURES)} SVG figures and matching Mermaid sources in {OUT}')


if __name__ == '__main__':
    main()
