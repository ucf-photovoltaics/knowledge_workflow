# /// script
# requires-python = ">=3.10"
# dependencies = ["shiny>=1.0", "openpyxl"]
# ///
"""Card view of an expert review workbook: one item at a time, answers saved straight into the workbook.

Put this file next to your reviewer-<name>.xlsx (close the workbook in Excel) and run:
    uv run review_app.py [path/to/reviewer-<name>.xlsx]
Keys: 1-6 pick an answer, left/right arrows move between cards. On a touch screen, swipe left or right.
Below each card, the term's domain graph: its parents up to BFO, its siblings, its children and its relations. Click any
term to move there, or find one by name. The graphs come from review_graphs/<review>.json.gz next to this file.
"""
import gzip
import json
import sys
from html import escape
from pathlib import Path

from openpyxl import load_workbook
from shiny import App, reactive, render, run_app, ui

HERE = Path(__file__).resolve().parent
BOOK = Path(sys.argv[1]) if len(sys.argv) > 1 else next(iter(sorted(HERE.glob("reviewer-*.xlsx"))), None)
HIDE = {"Item", "Answer", "Notes", "Better parent"}


def load(book):
    """Cards from every review sheet; answers come from the sheet's drop-down, hints from the Start here sheet."""
    wb = load_workbook(book)
    hints, current = {}, None
    for a, _, _, d in wb["Start here"].iter_rows(max_col=4, values_only=True):
        if a and str(a).endswith(": answers"):
            current = str(a)[:-len(": answers")]
            hints[current] = {}
        elif a:
            current = None
        elif current and d and ":" in str(d):
            k, v = str(d).split(":", 1)
            hints[current][k.strip()] = v.strip()
    cards = []
    for ws in wb.worksheets[1:]:
        header = [c.value for c in ws[2]]
        cols = {h: i + 1 for i, h in enumerate(header)}
        answers = ws.data_validations.dataValidation[0].formula1.strip('"').split(",")
        for r in range(3, ws.max_row + 1):
            row = {h: ws.cell(r, cols[h]).value for h in header}
            cards.append({"sheet": ws.title, "row": r, "cols": cols, "question": ws.cell(1, 1).value,
                          "answers": answers, "hints": hints.get(ws.title, {}),
                          "item": row.get("Item"), "fields": {h: row[h] for h in header if h not in HIDE and row[h]},
                          "answer": row.get("Answer") or "", "notes": row.get("Notes") or "",
                          "better": row.get("Better parent") or "", "has_better": "Better parent" in cols})
    return cards


def load_graphs(cards):
    """This review's domain graphs: the review_graphs/*.json.gz file whose items show the same terms as the cards."""
    best, hits_best = None, 0
    folders = [HERE / "review_graphs", HERE] + ([BOOK.parent, BOOK.parent / "review_graphs"] if BOOK else [])
    for folder in dict.fromkeys(folders):
        for path in sorted(folder.glob("*.json.gz")):
            try:
                data = json.loads(gzip.decompress(path.read_bytes()))
            except (OSError, ValueError):
                continue
            hits = 0
            for c in cards:
                ref = data.get("items", {}).get(c["item"])
                node = data["graphs"][ref[0]]["nodes"].get(ref[1], {}) if ref else {}
                hits += node.get("l") == c["fields"].get("Term")
            if hits > hits_best:
                best, hits_best = data, hits
    if not best or hits_best < len(cards) / 2:
        return None
    for g in best["graphs"].values():  # children and incoming relations, for walking the graph both ways
        g["kids"], g["back"] = {}, {}
        for k, n in g["nodes"].items():
            for p in n["p"]:
                g["kids"].setdefault(p, []).append(k)
        for s, links in g["rel"].items():
            for name, o in links:
                g["back"].setdefault(o, []).append([name, s])
    return best


CARDS = load(BOOK) if BOOK and BOOK.exists() else []
WHO = BOOK.stem.removeprefix("reviewer-").title() if BOOK else ""
GRAPHS = load_graphs(CARDS) if CARDS else None
BOX_W, BOX_H, ROW_H, WIDTH = 160, 38, 66, 900


def short_label(text, n=22):
    text = str(text)
    return text if len(text) <= n else text[:n - 1] + "…"


def svg_graph(g, focus, term, marked):
    """The focus term with its parents above (up to BFO), its siblings beside it and its children below."""
    nodes = g["nodes"]
    chain, seen = [], {focus}
    while nodes.get(chain[-1] if chain else focus, {}).get("p") and len(chain) < 20:
        p = nodes[chain[-1] if chain else focus]["p"][0]
        if p in seen or p not in nodes:
            break
        seen.add(p)
        chain.append(p)
    chain.reverse()
    if len(chain) > 6:  # the root, a gap, and the nearest four
        chain = chain[:1] + [None] + chain[-4:]
    parent = nodes[focus]["p"][0] if nodes[focus]["p"] else None
    siblings = sorted((k for k in g["kids"].get(parent, []) if k != focus), key=lambda k: nodes[k]["l"].lower())
    children = sorted(g["kids"].get(focus, []), key=lambda k: nodes[k]["l"].lower())
    left, right = siblings[:2], siblings[2:4]
    rows = [[k] for k in chain] + [left + [focus] + right] + ([children[:5]] if children else [])
    height = ROW_H * len(rows) + 30
    place, parts = {}, []
    for r, row in enumerate(rows):
        y = 16 + r * ROW_H
        x0 = (WIDTH - len(row) * BOX_W - (len(row) - 1) * 12) / 2
        for i, k in enumerate(row):
            place[k if k is not None else f"gap{r}"] = (x0 + i * (BOX_W + 12), y)
    def centre(k, top):
        x, y = place[k]
        return x + BOX_W / 2, y + (0 if top else BOX_H)
    for r in range(1, len(rows)):  # every box hangs from the box above it in the chain (siblings from the parent)
        above = rows[r - 1][0] if r <= len(chain) else focus
        above_key = above if above is not None else f"gap{r - 1}"
        for k in rows[r]:
            (x1, y1), (x2, y2) = centre(above_key, False), centre(k if k is not None else f"gap{r}", True)
            parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#cbd5e1" stroke-width="1.5"/>')
    for key_, (x, y) in place.items():
        if key_.startswith("gap") and key_ not in nodes:
            parts.append(f'<text x="{x + BOX_W / 2}" y="{y + 24}" text-anchor="middle" fill="#6b7280">⋮</text>')
            continue
        n = nodes[key_]
        external = not key_.startswith("k") or n.get("s")
        fill, text, stroke, width, dash = "#ffffff", "#111827", "#94a3b8", 1, ""
        if external:
            fill, dash = "#f3f4f6", ' stroke-dasharray="4 3"'
        if key_ in marked:
            stroke, width = "#16a34a", 3
        if key_ == term:
            stroke, width = "#2563eb", 3
        if key_ == focus:
            fill, text, stroke = "#2563eb", "#ffffff", "#1d4ed8"
        tip = escape(n["l"] + (f" ({n['s']})" if n.get("s") else "") + (f": {n['d']}" if n.get("d") else ""))
        parts.append(f'<g data-focus="{escape(key_)}" style="cursor:pointer"><title>{tip}</title>'
                     f'<rect x="{x}" y="{y}" width="{BOX_W}" height="{BOX_H}" rx="8" fill="{fill}" stroke="{stroke}" '
                     f'stroke-width="{width}"{dash}/><text x="{x + BOX_W / 2}" y="{y + 24}" text-anchor="middle" '
                     f'font-size="13" fill="{text}">{escape(short_label(n["l"]))}</text></g>')
    notes = []
    if len(siblings) > 4:
        notes.append(f"{len(siblings) - 4} more siblings")
    if len(children) > 5:
        notes.append(f"{len(children) - 5} more children")
    if notes:
        parts.append(f'<text x="{WIDTH - 6}" y="{height - 6}" text-anchor="end" font-size="12" fill="#6b7280">'
                     f'{escape(", ".join(notes))} (find them by name)</text>')
    return f'<svg viewBox="0 0 {WIDTH} {height}" width="100%" role="img">{"".join(parts)}</svg>'


def chip(g, k, before="", after=""):
    return ui.tags.span(before, ui.tags.b(g["nodes"][k]["l"]), after, class_="chip", **{"data-focus": k})

CSS = """
body { background: #f4f5f7; }
.card { background: #fff; border-radius: 14px; padding: 22px 26px; box-shadow: 0 2px 10px rgba(0,0,0,.08); margin-top: 12px; }
.check { font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: #6b7280; }
.question { font-size: 1.15rem; font-weight: 600; margin: 4px 0 16px; }
.concept { border-left: 4px solid #2563eb; padding: 4px 0 4px 14px; margin: 10px 0; }
.concept.parent { border-color: #16a34a; }
.role { font-size: .75rem; text-transform: uppercase; letter-spacing: .06em; color: #6b7280; }
.name { font-size: 1.35rem; font-weight: 700; }
.def { margin-top: 2px; } .def b { font-weight: 600; }
.judged { background: #fff7e0; border-radius: 8px; padding: 8px 12px; margin-top: 6px; font-size: 1.05rem; }
.link { font-weight: 700; font-size: 1.05rem; color: #374151; margin: 4px 0 4px 18px; }
.note { font-size: .82rem; color: #6b7280; }
.quotes h6 { margin: 16px 0 6px; color: #6b7280; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; }
blockquote { border-left: 3px solid #cbd5e1; margin: 0 0 8px; padding: 2px 0 2px 12px; }
blockquote p { margin: 0; font-style: italic; } blockquote cite { font-size: .8rem; color: #6b7280; }
.found { font-size: .82rem; color: #6b7280; margin-top: 10px; white-space: pre-wrap; }
.answers { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0 12px; }
.answers button { border: 1px solid #cbd5e1; background: #fff; border-radius: 10px; padding: 10px 14px; cursor: pointer; }
.answers button.on { background: #2563eb; color: #fff; border-color: #2563eb; }
.answers button small { opacity: .6; margin-right: 6px; }
.hint { font-size: .85rem; color: #6b7280; min-height: 1.2em; }
.nav { display: flex; justify-content: space-between; margin-top: 14px; }
.bar { height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden; }
.bar div { height: 100%; background: #16a34a; }
.graph h5 { margin: 0 0 4px; } .graph .legend { font-size: .8rem; color: #6b7280; margin-bottom: 8px; }
.chip { display: inline-block; border: 1px solid #cbd5e1; border-radius: 14px; padding: 3px 10px; margin: 3px 4px 3px 0;
        cursor: pointer; font-size: .88rem; background: #fff; }
.chip:hover, [data-focus]:hover rect { filter: brightness(.95); }
.selected { background: #f8fafc; border-radius: 8px; padding: 8px 12px; margin: 6px 0 10px; font-size: .92rem; }
.links h6 { margin: 10px 0 4px; color: #6b7280; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; }
"""
JS = """
const send = (name, value) => Shiny.setInputValue(name, {value: value, at: Date.now()});
document.addEventListener('keydown', e => {
  if (['TEXTAREA', 'INPUT'].includes(e.target.tagName)) return;
  if (e.key >= '1' && e.key <= '9') send('pick', Number(e.key) - 1);
  if (e.key === 'ArrowRight') send('nav', 1);
  if (e.key === 'ArrowLeft') send('nav', -1);
});
document.addEventListener('click', e => {
  const node = e.target.closest('[data-focus]');
  if (node) send('focus', node.dataset.focus);
});
let x0 = null;
document.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; });
document.addEventListener('touchend', e => {
  if (x0 === null) return;
  const dx = e.changedTouches[0].clientX - x0; x0 = null;
  if (Math.abs(dx) > 70) send('nav', dx < 0 ? 1 : -1);
});
"""

def concept(role, name, definition, judged=False, note="", kind=""):
    """A term in bold with its definition underneath; the definition being judged is highlighted."""
    text = definition or "No definition given."
    return ui.div(ui.div(role, class_="role"), ui.div(name, class_="name"),
                  ui.div(text, class_="judged" if judged else "def"),
                  ui.div(note, class_="note") if note else None, class_=f"concept {kind}")


def quotes(text):
    """'[Paper title] quote' lines as block quotes with the paper as the citation."""
    out = []
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("(no "):
            continue
        source, sep, body = line[1:].partition("] ") if line.startswith("[") else ("", "", line)
        if not sep:
            source, body = "", line
        out.append(ui.tags.blockquote(ui.p(f"“{body}”"), ui.tags.cite(source) if source else None))
    return ui.div(ui.tags.h6("From the papers"), *out, class_="quotes") if out else None


def body(f):
    """Term, definition and parent (or target) in bold, then the paper quotes and where the term was found."""
    if "Parent" in f:
        main = [concept("Term", f.get("Term"), f.get("Term definition")), ui.div("is a kind of ↓", class_="link"),
                concept("Parent", f.get("Parent"), f.get("Parent definition"), kind="parent",
                        note=f"from {f['Parent from']}" if f.get("Parent from") else "")]
    elif "Relation" in f:
        main = [concept("Term", f.get("Term"), f.get("Term definition")), ui.div(f"{f['Relation']} ↓", class_="link"),
                concept("Outside term" if f.get("Kind") == "Mapping" else "Target", f.get("Target"),
                        f.get("Target definition"), kind="parent")]
    else:
        main = [concept("Term", f.get("Term"), f.get("Definition"), judged=True)]
    found = ui.div(f"Found in: {f['Found in']}", class_="found") if f.get("Found in") else None
    return [*main, quotes(f.get("Paper excerpts") or f.get("Evidence")), found]


app_ui = ui.page_fixed(
    ui.tags.style(CSS), ui.tags.script(JS),
    ui.h3(f"KWEAVE expert review: {WHO}" if WHO else "KWEAVE expert review"),
    ui.output_ui("progress"),
    ui.output_ui("card"),
    ui.div(ui.output_ui("graph_head"),
           ui.input_text("find", None, placeholder="Find a term in this domain", width="100%"),
           ui.output_ui("graph"), class_="card graph") if GRAPHS else None,
)


def server(input, output, session):
    first = next((n for n, c in enumerate(CARDS) if not c["answer"]), 0)
    at = reactive.value(first)
    saved = reactive.value(0)
    focus = reactive.value(None)  # the term the graph is centred on; None = this card's term

    @reactive.effect
    def _new_card():
        at()
        focus.set(None)

    @reactive.effect
    @reactive.event(input.focus)
    def _focus():
        focus.set(str(input.focus()["value"]))

    def card_graph():
        ref = GRAPHS["items"].get(CARDS[at()]["item"]) if GRAPHS and CARDS else None
        return (GRAPHS["graphs"][ref[0]], ref[1]) if ref and ref[0] in GRAPHS["graphs"] else (None, None)

    @render.ui
    def graph_head():
        g, _ = card_graph()
        if not g:
            return ui.p("No domain graph for this item.")
        return ui.div(ui.tags.h5(f"In the {g['domain']} ontology"),
                      ui.div("Blue: the term shown · blue outline: this card's term · green outline: the parent or "
                             "target on this card · grey dashed: an outside ontology (CCO, BFO, MDS-Onto, ...). "
                             "Click a term to move there; hover for its definition.", class_="legend"))

    @render.ui
    def graph():
        g, term = card_graph()
        if not g or term not in g["nodes"]:
            return None
        nodes = g["nodes"]
        f = focus() if focus() in nodes else term
        fields = CARDS[at()]["fields"]
        wanted = {fields.get("Parent"), fields.get("Target")} - {None}
        near = nodes[term]["p"] + [o for _, o in g["rel"].get(term, [])]
        marked = {k for k in near if k in nodes and nodes[k]["l"] in wanted}
        n = nodes[f]
        selected = ui.div(ui.tags.b(n["l"]), f" ({n['s']})" if n.get("s") else "",
                          ui.div(n.get("d") or "No definition given."),
                          ui.span("← back to this card's term", class_="chip", **{"data-focus": term}) if f != term else None,
                          class_="selected")
        out_links = [chip(g, o, f"{name} → ") for name, o in g["rel"].get(f, [])[:10] if o in nodes]
        in_links = [chip(g, s, "", f" → {name}") for name, s in g["back"].get(f, [])[:10] if s in nodes]
        query = (input.find() or "").strip().lower()
        found = sorted((k for k, x in nodes.items() if query in x["l"].lower()), key=lambda k: len(nodes[k]["l"]))[:12] \
            if len(query) >= 2 else []
        return ui.div(
            ui.div(ui.tags.h6("Matches"), *[chip(g, k) for k in found], class_="links") if found else
            (ui.div("No term with that name in this domain.", class_="legend") if len(query) >= 2 else None),
            selected, ui.HTML(svg_graph(g, f, term, marked)),
            ui.div(ui.tags.h6(f"{n['l']} links to"), *out_links, class_="links") if out_links else None,
            ui.div(ui.tags.h6(f"Linked to {n['l']}"), *in_links, class_="links") if in_links else None)

    def text(name, default):
        try:
            return input[name]() or ""
        except Exception:
            return default

    def persist(card):
        card["notes"] = text("notes", card["notes"])
        if card["has_better"]:
            card["better"] = text("better", card["better"])
        try:
            wb = load_workbook(BOOK)
            ws = wb[card["sheet"]]
            ws.cell(card["row"], card["cols"]["Answer"]).value = card["answer"] or None
            ws.cell(card["row"], card["cols"]["Notes"]).value = card["notes"] or None
            if card["has_better"]:
                ws.cell(card["row"], card["cols"]["Better parent"]).value = card["better"] or None
            wb.save(BOOK)
        except PermissionError:
            ui.notification_show("Couldn't save: close the workbook in Excel, then answer again.", type="error",
                                 duration=8)
        saved.set(saved() + 1)

    def go(step):
        persist(CARDS[at()])
        at.set(min(max(at() + step, 0), len(CARDS) - 1))

    @reactive.effect
    @reactive.event(input.pick)
    def _pick():
        card, n = CARDS[at()], int(input.pick()["value"])
        if n < len(card["answers"]):
            card["answer"] = card["answers"][n]
            go(1)

    @reactive.effect
    @reactive.event(input.nav)
    def _nav():
        go(int(input.nav()["value"]))

    @reactive.effect
    @reactive.event(input.next_open)
    def _next_open():
        todo = [n for n, c in enumerate(CARDS) if not c["answer"]]
        if todo:
            persist(CARDS[at()])
            at.set(next((n for n in todo if n > at()), todo[0]))

    @render.ui
    def progress():
        saved()
        done = sum(bool(c["answer"]) for c in CARDS)
        note = (ui.p(f"All {len(CARDS)} answered. Thank you! Send {BOOK.name} back to Brent.")
                if CARDS and done == len(CARDS) else ui.p(f"{done} of {len(CARDS)} answered"))
        return ui.div(note, ui.div(ui.div(style=f"width:{100 * done / max(len(CARDS), 1):.0f}%"), class_="bar"))

    @render.ui
    def card():
        if not CARDS:
            return ui.div(ui.p("No reviewer workbook found. Put this file next to your reviewer-<name>.xlsx, or run "
                               "uv run review_app.py path/to/reviewer-<name>.xlsx"), class_="card")
        n = at()
        saved()
        c = CARDS[n]
        buttons = [ui.tags.button(ui.tags.small(str(k + 1)), a, class_="on" if a == c["answer"] else "",
                                  title=c["hints"].get(a, ""),
                                  onclick=f"Shiny.setInputValue('pick', {{value: {k}, at: Date.now()}})")
                   for k, a in enumerate(c["answers"])]
        extra = [ui.input_text("better", "Better parent (optional)", c["better"], width="100%")] if c["has_better"] else []
        return ui.div(
            ui.div(f"{c['sheet']} · card {n + 1} of {len(CARDS)}", class_="check"),
            ui.div(c["question"], class_="question"),
            *body(c["fields"]),
            ui.div(*buttons, class_="answers"),
            ui.div(c["hints"].get(c["answer"], "Hover an answer to see what it means."), class_="hint"),
            *extra,
            ui.input_text_area("notes", "Notes (optional)", c["notes"], width="100%", rows=2),
            ui.div(ui.tags.button("← Back", onclick="Shiny.setInputValue('nav', {value: -1, at: Date.now()})"),
                   ui.input_action_button("next_open", "Next unanswered"),
                   ui.tags.button("Next →", onclick="Shiny.setInputValue('nav', {value: 1, at: Date.now()})"),
                   class_="nav"),
            class_="card")


app = App(app_ui, server)

if __name__ == "__main__":
    run_app(app, launch_browser=True)
