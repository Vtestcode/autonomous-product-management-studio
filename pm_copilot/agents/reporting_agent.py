"""Reporting agent that creates concise weekly product reports."""

from __future__ import annotations

import json
from typing import List

from crewai import Agent, Crew, LLM, Process, Task

from pm_copilot.config import get_model_name, get_temperature, is_verbose


def build_reporting_agent() -> Agent:
    verbose = is_verbose()
    llm = LLM(model=get_model_name(), temperature=get_temperature())
    return Agent(
        role="ReportingAgent",
        goal="Create concise weekly PM updates that summarize insights, decisions, and next steps.",
        backstory=(
            "You are a product operations manager who writes crisp weekly updates for leadership and cross-functional teams. "
            "You emphasize what changed, what matters, and what should happen next."
        ),
        llm=llm,
        verbose=verbose,
        allow_delegation=False,
    )


def generate_weekly_report(
    problem_briefs: str,
    prioritized_opportunities: str,
    prd_documents: List[str],
    metrics_snapshot: dict,
) -> str:
    agent = build_reporting_agent()
    prd_blob = "\n\n---\n\n".join(prd_documents) if prd_documents else "No PRDs drafted in this cycle."
    metrics_blob = json.dumps(metrics_snapshot, indent=2) if metrics_snapshot else "{}"

    description = f"""
Create a short weekly product report in markdown using the information below.

Problem briefs:
{problem_briefs}

Prioritized opportunities:
{prioritized_opportunities}

Drafted or updated PRDs:
{prd_blob}

Metrics snapshot:
{metrics_blob}

Instructions:
1. Write a concise leadership-ready weekly report.
2. Include these sections:
   - Weekly Product Report
   - Top Problems and Opportunities
   - PRDs Drafted or Updated
   - KPI Snapshot
   - Recommended Next Steps
3. Keep it to roughly 500-900 words.
4. Call out notable risks or unknowns.
5. Return markdown only.
""".strip()

    expected_output = "A concise markdown weekly PM report with the requested sections and actionable next steps."

    task = Task(description=description, expected_output=expected_output, agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=is_verbose())
    result = crew.kickoff()
    return getattr(result, "raw", str(result)).strip()
