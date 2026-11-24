"""Numbers typed in the docs must come from the pipeline output.

Every figure in the change-order section of results.md has to be a value
of docs/output/change_orders.json (a count, a year, or a share written as
a percentage). The section drifted three times in one day of review; this
test makes the next drift fail instead of reaching a reader.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+(?:\.\d+)?%?")


def section(path: Path, heading: str) -> str:
    text = path.read_text()
    start = text.index(heading)
    end = text.find("\n## ", start + len(heading))
    return text[start + len(heading) : end if end != -1 else None]


def allowed_values(obj) -> set[str]:
    out: set[str] = set()
    if isinstance(obj, dict):
        for v in obj.values():
            out |= allowed_values(v)
    elif isinstance(obj, list):
        for v in obj:
            out |= allowed_values(v)
    elif isinstance(obj, bool):
        pass
    elif isinstance(obj, int):
        out |= {str(obj), f"{obj:,}"}
    elif isinstance(obj, float):
        out |= {f"{obj * 100:.1f}%", f"{obj * 100:.0f}%", str(obj)}
    elif isinstance(obj, str):
        out |= set(NUMBER.findall(obj))
    return out


def test_change_order_figures_in_results_come_from_the_output():
    data = json.loads((ROOT / "docs/output/change_orders.json").read_text())
    allowed = allowed_values(data)
    text = section(ROOT / "docs/model/results.md", "## 6. Change orders in Germany (appendix)")
    text = re.sub(r"\]\([^)]*\)", "]", text)  # link targets
    text = re.sub(r"`[^`]*`", "", text)  # file names
    stray = [n for n in NUMBER.findall(text) if n not in allowed]
    assert not stray, f"figures not in change_orders.json: {stray}"
