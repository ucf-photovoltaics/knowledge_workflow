"""Remove copied paper text from run outputs before they leave this machine (the Cloud Run image).

    python scripts/strip_paper_text.py outputs

papers/*.json keep, in raw_calls, the exact text of every extraction call: the paper itself. The dashboard never shows
it (dpv_dashboard/catalog.py drops it), so the deployed copy goes without. Everything else in the record stays.

Author: Brent Thompson <brent.thompson@ucf.edu>
"""
import json
import sys
from pathlib import Path


def strip(root: Path) -> int:
    changed = 0
    for path in root.rglob("papers/*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(record, dict) and "raw_calls" in record:
            record.pop("raw_calls")
            path.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
            changed += 1
    return changed


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs")
    print(f"removed paper text from {strip(root)} paper records under {root}")
