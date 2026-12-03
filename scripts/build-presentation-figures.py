"""Build UCF Knowledge Workflow presentation figures without reading run data.

Author: Brent Thompson <brent.thompson@ucf.edu>
SVG generation uses the standard library. --export additionally needs PyMuPDF.
"""
import argparse
from html import escape
from pathlib import Path
import re


OUT = Path(__file__).resolve().parents[1] / 'docs/figures/presentation'
INK, GOLD, MUTED = '#17191e', '#bc901f', '#58616d'
PALE, LINE = '#faf7ee', '#d8dce2'


class Figure:
    """Small SVG drawing surface with explicit coordinates and accessible metadata."""

    def __init__(self, title, subtitle, description):
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#9097a1"/></marker></defs>',
            '<rect width="1600" height="900" fill="white"/>',
            '<g font-family="Arial">',
        ]
        self.text(64, 49, 'UCF  /  KNOWLEDGE WORKFLOW', 18, GOLD, bold=True)
        self.text(64, 112, title, 46, bold=True)
        self.text(64, 153, subtitle, 23, MUTED)
        self.parts.append(f'<path d="M64 184 H1536" stroke="{LINE}"/>')

    def text(self, x, y, label, size=24, color=INK, bold=False, anchor='start'):
        self.parts.append(f'<text x="{x}" y="{y}" font-family="Helvetica" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(label)}</text>')

    def box(self, x, y, w, h, fill='white', stroke=LINE, radius=18):
        if w <= 0 or h <= 0:
            raise ValueError('Figure boxes require positive width and height.')
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def path(self, d, dashed=False, arrow=True, color='#9097a1', width=2):
        dash = ' stroke-dasharray="8 7"' if dashed else ''
        self.parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{dash}/>')
        if arrow:
            # Explicit arrowheads survive SVG-to-PDF engines that omit SVG markers.
            x = y = px = py = 0.0
            for command, numbers in re.findall(r'([MHVL])([\d .,-]+)', d):
                values = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', numbers)]
                px, py = x, y
                if command in ('M', 'L'):
                    x, y = values
                elif command == 'H':
                    x = values[0]
                else:
                    y = values[0]
            length = ((x - px) ** 2 + (y - py) ** 2) ** .5
            if length <= 0:
                raise ValueError(f'Arrow needs a nonzero final segment: {d}')
            ux, uy = (x - px) / length, (y - py) / length
            points = f'{x},{y} {x - ux * 11 - uy * 5},{y - uy * 11 + ux * 5} {x - ux * 11 + uy * 5},{y - uy * 11 - ux * 5}'
            self.parts.append(f'<polygon points="{points}" fill="{color}"/>')

    def dot(self, x, y, r=9, fill=GOLD):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')

    def network(self, x, y, scale=1):
        points = [(0, 0), (75, -30), (148, 15), (45, 72), (132, 83)]
        for a, b in [(0, 1), (1, 2), (0, 3), (1, 3), (2, 4), (3, 4)]:
            ax, ay = points[a]; bx, by = points[b]
            self.path(f'M{x + ax * scale} {y + ay * scale} L{x + bx * scale} {y + by * scale}', arrow=False, color='#b8bcc3')
        for i, (dx, dy) in enumerate(points):
            self.dot(x + dx * scale, y + dy * scale, 11 * scale, GOLD if i in (1, 3) else INK)

    def footer(self, message):
        self.path('M64 812 H1536', arrow=False, color=LINE)
        self.text(64, 851, message, 20, MUTED)

    def svg(self):
        return '\n'.join(self.parts + ['</g></svg>']) + '\n'


def architecture():
    f = Figure('An architecture for evidence-linked knowledge',
               'Scientific sources become structured knowledge that researchers can inspect.',
               'Sources feed a fixed workflow engine. Separate formal and literature products feed researcher views. Shared model services, ontology lookup and provenance support execution.')
    columns = [(64, 260, 'SOURCES'), (378, 420, 'WORKFLOW ENGINE'),
               (852, 310, 'KNOWLEDGE PRODUCTS'), (1216, 320, 'RESEARCHER')]
    for x, w, label in columns:
        f.text(x, 239, label, 17, MUTED, True)
        f.box(x, 263, w, 358, PALE if x == 378 else 'white', GOLD if x == 378 else LINE)
    for y, title, detail in [(315, 'Literature', 'Zotero + scientific PDFs'), (445, 'Reference ontologies', 'BFO / CCO + domain sources')]:
        f.text(86, y, title, 22, bold=True)
        f.text(86, y + 38, detail, 17, MUTED)
    f.text(405, 310, 'Fixed orchestration', 28, bold=True)
    for y, title, detail in [(365, 'Extract + normalize', 'Paper records and canonical concepts'), (449, 'Place + enrich', 'Class hierarchy and definitions'), (533, 'Map + export', 'External alignment and RDF layers')]:
        f.text(405, y, title, 25, bold=True)
        f.text(405, y + 31, detail, 20, MUTED)
    for y, title, detail in [(315, 'Formal ontologies', 'Domain OWL + master mappings'), (425, 'Literature layer', 'Claims, quotes and source links'), (535, 'Assessment records', 'Quality findings + run reports')]:
        f.text(875, y, title, 24, bold=True)
        f.text(875, y + 35, detail, 17, MUTED)
    f.network(1265, 338, .95)
    f.text(1240, 495, 'Research dashboard', 25, bold=True)
    f.text(1240, 538, 'Search / graph / cited chat', 21, MUTED)
    f.text(1240, 574, 'Evidence and review views', 21, MUTED)
    for start, end in [(324, 378), (798, 852), (1162, 1216)]:
        f.path(f'M{start + 6} 440 H{end - 8}')
    f.box(378, 671, 784, 91, INK, INK)
    f.text(410, 709, 'SHARED EXECUTION SUPPORT', 16, '#e6c15e', True)
    f.text(410, 744, 'Model services  /  ontology store  /  provenance + caches', 23, 'white')
    f.path('M588 671 V630', dashed=True)
    f.footer('Formal ontology and literature evidence remain separate, connected products.')
    return f


def research_story():
    f = Figure('From a reading collection to connected knowledge',
               'One research workflow, four progressively richer representations.',
               'Conceptual workflow showing literature, evidence-linked concepts, domain ontologies and cross-domain knowledge. No measured results or real mappings are depicted.')
    xs = [64, 443, 822, 1201]
    headings = ['Scientific papers', 'Evidence-linked concepts', 'Domain ontologies', 'Connected knowledge']
    descriptions = [('Acquire and parse', 'Retain quotes and figure links'), ('Normalize vocabulary', 'Preserve paper-level provenance'), ('Place, enrich and align', 'Export formal and literature layers'), ('Map across domains', 'Explore shared concepts')]
    for i, x in enumerate(xs):
        f.text(x, 246, f'0{i + 1}', 24, GOLD, True)
        f.box(x, 280, 335, 270, PALE if i % 2 == 0 else 'white')
        f.text(x, 604, headings[i], 26, bold=True)
        for j, line in enumerate(descriptions[i]):
            f.text(x, 650 + j * 34, line, 21, MUTED)
        if i < 3:
            f.path(f'M{x + 345} 416 H{x + 369}')
    for dx, dy in [(0, 0), (15, -13), (30, -26)]:
        f.box(135 + dx, 349 + dy, 134, 155, 'white', '#b8bcc3', 5)
    for y in [366, 390, 414, 438]:
        f.path(f'M181 {y} H268', arrow=False, color=GOLD if y == 414 else LINE, width=5)
    f.network(519, 380, 1.2)
    f.box(530, 490, 161, 34, INK, INK, 7)
    f.text(610, 514, 'SOURCE QUOTE', 15, 'white', True, 'middle')
    f.dot(989, 330, 13)
    f.path('M989 345 V390 M904 390 H1074 M904 390 V433 M989 390 V433 M1074 390 V433', arrow=False)
    for x in [904, 989, 1074]:
        f.dot(x, 448, 13, INK)
        f.path(f'M{x} 463 V492', arrow=False)
        f.dot(x, 505, 8)
    f.network(1240, 362, .65)
    f.network(1348, 447, .65)
    f.path('M1336 372 L1397 427', dashed=True, arrow=False, color=GOLD, width=4)
    f.footer('Conceptual overview. Generated knowledge retains review needs and source-evidence boundaries.')
    return f


def integration():
    f = Figure('Connect domains while preserving their identities',
               'A master mapping layer links selected formal ontologies.',
               'Three illustrative source domain graphs link to a master mapping layer. Literature layers remain with their domains. Diagram connections are conceptual, not observed mapping results.')
    for x, label in [(64, 'Techno-economic analysis'), (566, 'Reliability'), (1068, 'Si-TOPCon')]:
        f.box(x, 239, 468, 286)
        f.text(x + 26, 280, label, 27, bold=True)
        f.network(x + 145, 348, .9)
        f.text(x + 26, 491, 'Formal domain ontology', 22, MUTED)
        f.box(x, 553, 468, 58, PALE, '#e7dab6', 10)
        f.text(x + 234, 590, 'Separate literature + evidence layer', 21, MUTED, anchor='middle')
    f.box(390, 690, 820, 89, INK, INK)
    f.text(800, 728, 'MASTER MAPPING LAYER', 26, '#e6c15e', True, 'middle')
    f.text(800, 761, 'Cross-domain mappings + bridge concept sets', 22, 'white', anchor='middle')
    # Route formal inputs around their literature-layer cards to avoid implying a union.
    for d in ['M298 525 V539 H548 V654 H456 V690', 'M800 525 V539 H1048 V678 H800 V690', 'M1302 525 V539 H1558 V654 H1144 V690']:
        f.path(d)
    f.footer('Illustrative domains and links. Integration preserves source ontologies and does not union literature layers.')
    return f


def evidence():
    f = Figure('Make every research claim inspectable',
               'Navigate from an assertion to its source and its conceptual context.',
               'A conceptual literature claim is linked to a quote and paper, and to a canonical concept with a retained formal class where available. Connections are illustrative.')
    f.box(566, 352, 468, 187, INK, INK)
    f.text(800, 402, 'LITERATURE CLAIM', 19, '#e6c15e', True, 'middle')
    f.text(800, 452, 'Assertion + conditions', 32, 'white', True, 'middle')
    f.text(800, 496, 'Source-scoped claim identity', 23, '#e0e2e5', anchor='middle')
    nodes = [(64, 244, 'Source quote', 'Verbatim text + quote status'),
             (64, 566, 'Scientific paper', 'Paper identity + figure context'),
             (1096, 244, 'Canonical concept', 'Original-to-canonical lineage'),
             (1096, 566, 'Ontology class', 'Domain IRI, when retained')]
    for x, y, title, detail in nodes:
        f.box(x, y, 440, 147, PALE if x == 64 else 'white')
        f.text(x + 28, y + 53, title, 30, bold=True)
        f.text(x + 28, y + 102, detail, 22, MUTED)
    f.path('M566 414 H534 V318 H504')
    f.path('M284 391 V566')
    f.path('M1034 414 H1065 V318 H1096')
    f.path('M1316 391 V566')
    f.text(299, 488, 'comes from', 19, MUTED)
    f.text(1331, 488, 'placed as', 19, MUTED)
    f.text(800, 649, 'Evidence trace and formal representation', 29, bold=True, anchor='middle')
    f.text(800, 690, 'Connected for inspection; distinct in what they assert.', 24, MUTED, anchor='middle')
    f.footer('Conceptual schema. Quote matching checks text presence; it does not establish scientific support.')
    return f


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true', help='Also write 3200 x 1800 PNGs and vector PDFs using PyMuPDF.')
    args = parser.parse_args()
    if args.export:
        try:
            import pymupdf
        except ImportError as exc:
            raise SystemExit('--export needs PyMuPDF. Use the existing dashboard environment or install it in an isolated environment.') from exc
    OUT.mkdir(parents=True, exist_ok=True)
    for name, build in [('system-architecture', architecture), ('research-story', research_story),
                        ('cross-domain-integration', integration), ('evidence-trace', evidence)]:
        target = OUT / name
        target.with_suffix('.svg').write_text(build().svg(), encoding='utf-8')
        if args.export:
            with pymupdf.open(target.with_suffix('.svg')) as svg:
                with pymupdf.open('pdf', svg.convert_to_pdf()) as pdf:
                    pdf.set_metadata({'title': name.replace('-', ' ').title(), 'author': 'UCF Knowledge Workflow',
                                      'subject': 'Conceptual architecture illustration; no measured results.'})
                    pdf.save(target.with_suffix('.pdf'), garbage=4, deflate=True)
                    pdf[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(target.with_suffix('.png'))
    print(f'Built four presentation figures in {OUT}')


if __name__ == '__main__':
    main()
