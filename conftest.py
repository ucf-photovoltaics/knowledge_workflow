"""Keep every test away from the real answer and embedding caches in outputs/cache.

Author: Brent Thompson <brent.thompson@ucf.edu>
"""
import os
import tempfile
from pathlib import Path

import pytest

# Before src.config is imported: anything that reads the paths at import time gets a throwaway location.
_SESSION = Path(tempfile.mkdtemp(prefix="kw-tests-"))
os.environ.setdefault("KW_ROWS_DB", str(_SESSION / "rows.sqlite3"))
os.environ.setdefault("KW_EMBED_DB", str(_SESSION / "embeddings.sqlite3"))


@pytest.fixture(autouse=True)
def _private_caches(tmp_path, monkeypatch):
    """A fresh answer and embedding cache per test, wherever the modules imported the paths."""
    from src import config
    from src.agents import base
    from src.tools import llm
    rows, embeddings = tmp_path / "_cache" / "rows.sqlite3", tmp_path / "_cache" / "embeddings.sqlite3"
    for module in (config, base):
        monkeypatch.setattr(module, "ROWS_DB", rows)
    for module in (config, llm):
        monkeypatch.setattr(module, "EMBED_DB", embeddings)
