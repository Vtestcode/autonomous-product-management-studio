"""Research agent for analyzing user feedback and producing problem briefs."""

from __future__ import annotations

from crewai import Agent, Crew, LLM, Process, Task

from pm_copilot.config import get_model_name, get_temperature, is_verbose


def build_research_agent() -> Agent:
    verbose = is_verbose()
    llm = LLM(model=get_model_name(), temperature=get_temperature())
    return Agent(
        role="ResearchAgent",
        goal=(
            "Read raw product feedback, synthesize recurring pain points, and produce crisp "
            "problem briefs that a product team can act on."
        ),
        backstory=(
            "You are a senior product researcher who converts messy qualitative feedback into "
            "clear themes, representative quotes, impacted user segments, and concise problem statements."
        ),
        llm=llm,
        verbose=verbose,
        allow_delegation=False,
    )


def run_research(feedback_corpus: str) -> str:
    agent = build_research_agent()
    description = f"""
Analyze the following product feedback corpus and produce a markdown report called 'Problem Briefs'.

Feedback corpus:
{feedback_corpus}

Instructions:
1. Cluster the feedback into 4 to 7 major themes.
2. For each theme, include:
   - Theme name
   - Problem statement
   - Evidence from feedback (paraphrased or short quoted snippets)
   - Affected user segment
   - Severity (Low, Medium, High)
   - Frequency estimate (Low, Medium, High)
   - Suggested product opportunity
3. End with a short executive summary listing the top 3 biggest problems.
4. Keep the output practical and PM-friendly.
5. Return markdown only.
""".strip()

    expected_output = (
        "Markdown problem briefs with 4 to 7 themes, each containing a problem statement, evidence, "
        "affected users, severity, frequency, and suggested opportunity, plus a short executive summary."
    )

    task = Task(description=description, expected_output=expected_output, agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=is_verbose())
    result = crew.kickoff()
    return getattr(result, "raw", str(result)).strip()
