"""Sequential orchestration for Autonomous Product Management Studio."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from pm_copilot.agents.prd_agent import generate_prd
from pm_copilot.agents.prioritization_agent import run_prioritization
from pm_copilot.agents.reporting_agent import generate_weekly_report
from pm_copilot.agents.research_agent import run_research
from pm_copilot.utils.file_utils import (
    gather_feedback_text,
    load_metrics,
    load_prd_template,
    parse_ranked_opportunities,
    save_json_output,
    save_output,
)


def run_product_cycle(
    feedback_file: Optional[str] = None,
    metrics_file: Optional[str] = None,
    top_n: int = 2,
) -> Dict[str, object]:
    feedback_corpus = gather_feedback_text(feedback_file)
    metrics_snapshot = load_metrics(metrics_file)
    return run_product_cycle_from_inputs(
        feedback_corpus=feedback_corpus,
        metrics_snapshot=metrics_snapshot,
        top_n=top_n,
        feedback_source=feedback_file or "ALL pm_copilot/data/*.txt and *.csv",
        metrics_source=metrics_file or "pm_copilot/data/metrics.json",
    )


def run_product_cycle_from_inputs(
    feedback_corpus: str,
    metrics_snapshot: Optional[Dict[str, object]] = None,
    top_n: int = 2,
    feedback_source: str = "custom input",
    metrics_source: str = "custom input",
) -> Dict[str, object]:
    prd_template = load_prd_template()
    metrics_snapshot = metrics_snapshot or {}

    problem_briefs = run_research(feedback_corpus)
    problem_briefs_path = save_output(problem_briefs, "problem_briefs")

    prioritized = run_prioritization(problem_briefs)
    prioritized_path = save_output(prioritized, "prioritized_opportunities")

    ranked_items = parse_ranked_opportunities(prioritized)
    prd_paths: List[str] = []
    prd_texts: List[str] = []

    for item in ranked_items[: max(1, top_n)]:
        prd_text = generate_prd(item["title"], item["details"], prd_template)
        prd_path = save_output(prd_text, f"prd_{item['rank']}_{item['slug']}")
        prd_paths.append(str(prd_path))
        prd_texts.append(prd_text)

    weekly_report = generate_weekly_report(
        problem_briefs=problem_briefs,
        prioritized_opportunities=prioritized,
        prd_documents=prd_texts,
        metrics_snapshot=metrics_snapshot,
    )
    weekly_report_path = save_output(weekly_report, "weekly_report")

    summary = {
        "inputs": {
            "feedback_file": feedback_source,
            "metrics_file": metrics_source,
            "top_n": top_n,
        },
        "artifacts": {
            "problem_briefs": str(problem_briefs_path),
            "prioritized_opportunities": str(prioritized_path),
            "prds": prd_paths,
            "weekly_report": str(weekly_report_path),
        },
        "artifact_contents": {
            "problem_briefs": problem_briefs,
            "prioritized_opportunities": prioritized,
            "prds": [
                {
                    "rank": item["rank"],
                    "title": item["title"],
                    "path": path,
                    "content": content,
                }
                for item, path, content in zip(ranked_items[: max(1, top_n)], prd_paths, prd_texts)
            ],
            "weekly_report": weekly_report,
        },
        "top_opportunities": [
            {"rank": item["rank"], "title": item["title"]}
            for item in ranked_items[: max(1, top_n)]
        ],
    }

    summary_path = save_json_output(summary, "run_summary")
    summary["summary_file"] = str(summary_path)
    return summary
