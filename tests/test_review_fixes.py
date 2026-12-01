"""Regression checks for the 2026-12-01 codebase review fixes.

Author: Brent Thompson <brent.thompson@ucf.edu>
"""
from unittest.mock import Mock

from src import run
from src.agents import base
from src.agents.base import Agent
from src.agents.extraction import _verify
from src.tools import llm
from src.tools.ledger import Ledger


def test_papers_without_a_citation_count_rank_last(monkeypatch):
    papers = [{"key": k, "title": k, "doi": k, "pdf": None} for k in ("none", "zero", "one", "many")]
    counts = {"zero": 0, "one": 1, "many": 9}
    monkeypatch.setattr(run.zotero, "list_items", lambda *a: papers)
    monkeypatch.setattr(run.citations, "counts",
                        lambda dois: {d: {"count": counts[d], "fetched": "today"} for d in dois if d in counts})

    def fetch(paper, *args):
        paper["pdf"], paper["pdf_source"] = "available.pdf", "cache"

    monkeypatch.setattr(run.zotero, "attach_pdf", fetch)
    chosen, _ = run.select_papers({"collection_key": "c", "library_id": "l"}, None)
    assert [p["key"] for p in chosen] == ["many", "one", "zero", "none"]


def test_quotes_from_captions_and_title_verify():
    paper = {"title": "Damp heat corrodes silver fingers",
             "sections": [{"heading": "Results", "text": "Series resistance rose after one thousand hours."}],
             "figures": [{"id": "F1", "caption": "Electroluminescence images show dark regions near the busbars."}]}
    x = {"relations": [{"evidence": "dark regions near the busbars"}],
         "causal": [{"evidence": "Damp heat corrodes silver fingers"}],
         "measurements": [{"evidence": "a sentence the paper never contains"}]}
    counts = _verify(x, paper)
    assert x["relations"][0]["evidence_status"] == "verified"
    assert x["causal"][0]["evidence_status"] == "verified"
    assert x["measurements"][0]["evidence_status"] == "unverified"
    assert counts["relations"] == {"items": 1, "verified": 1, "unevidenced": 0}


def test_refreshing_compute_marks_no_stage_complete(tmp_path):
    r = run.Run.__new__(run.Run)
    r.dir, r.manifest = tmp_path, {"stages": {}}
    r.ledger = Ledger(tmp_path / "ledger.jsonl")
    r.ledger.log("interoperability", "x", "m", llm.Usage(input_tokens=5, output_tokens=2))
    r.refresh_compute()
    assert r.manifest["stages"] == {}  # a crash after this leaves interop to be rerun on resume
    assert r.manifest["compute"]["total"]["calls"] == 1


def test_retry_says_the_reply_was_not_json(tmp_path, monkeypatch):
    class Probe(Agent):
        name = "enrichment"

    agent = Probe.__new__(Probe)
    agent._lock, agent.model, agent.profile = base.RLock(), "m", {"provider": "openai", "base_url": "u"}
    agent.system, agent.spent, agent.failures = "s", base.Counter(), base.Counter()
    agent.ledger = Ledger(tmp_path / "ledger.jsonl")
    monkeypatch.setattr(base, "REUSE_ANSWERS", False)
    chat = Mock(side_effect=[("not json", llm.Usage()), ('{"ok": true}', llm.Usage())])
    monkeypatch.setattr(base.llm, "chat", chat)
    assert agent.call("question", item="i") == {"ok": True}
    first, second = (c.args[1] for c in chat.call_args_list)
    assert first == "question" and second == "question" + base.RETRY_NOTE
