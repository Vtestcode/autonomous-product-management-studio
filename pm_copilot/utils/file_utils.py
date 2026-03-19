"""Utility helpers for file I/O, parsing, and output persistence."""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Dict, List, Optional

from pm_copilot.config import DATA_DIR, OUTPUTS_DIR, TEMPLATES_DIR, get_max_feedback_chars


def current_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")[:60] or "artifact"


def read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_csv_file(path: Path) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        rows.extend(read_csv_rows(f.read()))
    return rows


def read_csv_rows(csv_text: str) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    reader = csv.DictReader(StringIO(csv_text))
    for row in reader:
        rows.append({k: (v or "").strip() for k, v in row.items()})
    return rows


def format_csv_rows(rows: List[Dict[str, str]], source_name: str) -> str:
    lines: List[str] = [f"## CSV Source: {source_name}"]
    for index, row in enumerate(rows, start=1):
        normalized = "; ".join(f"{k}={v}" for k, v in row.items())
        lines.append(f"{index}. {normalized}")
    return "\n".join(lines)


def gather_feedback_text(feedback_file: Optional[str] = None) -> str:
    sources: List[str] = []

    if feedback_file:
        path = Path(feedback_file)
        if not path.exists():
            raise FileNotFoundError(f"Feedback file not found: {path}")
        paths = [path]
    else:
        txt_paths = sorted(DATA_DIR.glob("*.txt"))
        csv_paths = sorted(DATA_DIR.glob("*.csv"))
        paths = txt_paths + csv_paths

    if not paths:
        raise FileNotFoundError("No feedback files found. Add .txt or .csv files under pm_copilot/data/.")

    for path in paths:
        if path.suffix.lower() == ".txt":
            sources.append(f"## Text Source: {path.name}\n{read_text_file(path)}")
        elif path.suffix.lower() == ".csv":
            rows = read_csv_file(path)
            sources.append(format_csv_rows(rows, path.name))

    combined = "\n\n".join(sources).strip()
    return truncate_feedback_text(combined)


def build_feedback_corpus(
    text_feedback: Optional[str] = None,
    csv_feedback: Optional[str] = None,
    csv_source_name: str = "uploaded_feedback.csv",
) -> str:
    sources: List[str] = []

    if text_feedback and text_feedback.strip():
        sources.append(f"## Text Source: custom_feedback.txt\n{text_feedback.strip()}")

    if csv_feedback and csv_feedback.strip():
        rows = read_csv_rows(csv_feedback)
        if rows:
            sources.append(format_csv_rows(rows, csv_source_name))

    combined = "\n\n".join(sources).strip()
    if not combined:
        raise ValueError("Provide text feedback, CSV feedback, or both before running the workflow.")
    return truncate_feedback_text(combined)


def truncate_feedback_text(feedback_text: str) -> str:
    return feedback_text[: get_max_feedback_chars()]


def load_metrics(metrics_file: Optional[str] = None) -> Dict:
    path = Path(metrics_file) if metrics_file else DATA_DIR / "metrics.json"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def parse_metrics_json(metrics_text: str) -> Dict:
    payload = (metrics_text or "").strip()
    if not payload:
        return {}
    return json.loads(payload)


def load_prd_template() -> str:
    template_path = TEMPLATES_DIR / "prd_template.md"
    if not template_path.exists():
        raise FileNotFoundError(f"PRD template not found at: {template_path}")
    return template_path.read_text(encoding="utf-8")


def save_output(content: str, prefix: str, suffix: str = ".md") -> Path:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUTS_DIR / f"{prefix}_{current_timestamp()}{suffix}"
    path.write_text(content, encoding="utf-8")
    return path


def save_json_output(payload: Dict, prefix: str) -> Path:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUTS_DIR / f"{prefix}_{current_timestamp()}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def parse_ranked_opportunities(prioritization_markdown: str) -> List[Dict[str, str]]:
    """
    Parse the prioritized opportunities markdown.

    Expected format per opportunity:
    ### Opportunity 1: <title>
    - RICE Score: <score>
    - Reach: ...
    - Impact: ...
    - Confidence: ...
    - Effort: ...
    - Why now: ...
    - Recommendation: ...
    """
    pattern = re.compile(
        r"### Opportunity\s+(\d+):\s*(.+?)\n(.*?)(?=\n### Opportunity\s+\d+:|\Z)",
        re.DOTALL,
    )
    items: List[Dict[str, str]] = []

    for match in pattern.finditer(prioritization_markdown.strip()):
        rank, title, details = match.groups()
        items.append(
            {
                "rank": rank.strip(),
                "title": title.strip(),
                "details": details.strip(),
                "slug": slugify(title),
            }
        )

    if not items:
        fallback_title = "Top Opportunity"
        items.append(
            {
                "rank": "1",
                "title": fallback_title,
                "details": prioritization_markdown.strip(),
                "slug": slugify(fallback_title),
            }
        )

    return items
