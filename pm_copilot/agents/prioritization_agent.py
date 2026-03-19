"""Prioritization agent that ranks product opportunities using a simple RICE framework."""

from __future__ import annotations

from crewai import Agent, Crew, LLM, Process, Task

from pm_copilot.config import get_model_name, get_temperature, is_verbose


def build_prioritization_agent() -> Agent:
    verbose = is_verbose()
    llm = LLM(model=get_model_name(), temperature=get_temperature())
    return Agent(
        role="PrioritizationAgent",
        goal=(
            "Turn problem briefs into a ranked backlog of product opportunities using a clear and defensible framework."
        ),
        backstory=(
            "You are a product strategy lead who balances customer pain, business impact, confidence, and effort. "
            "You explain tradeoffs simply and avoid inflated scoring."
        ),
        llm=llm,
        verbose=verbose,
        allow_delegation=False,
    )


def run_prioritization(problem_briefs: str) -> str:
    agent = build_prioritization_agent()
    description = f"""
You are given a markdown report of problem briefs generated from product feedback.

Problem briefs:
{problem_briefs}

Task:
Use a lightweight RICE-style prioritization model to rank the most important product opportunities.

Instructions:
1. Identify 4 to 6 distinct product opportunities.
2. For each opportunity, provide rough values for:
   - Reach
   - Impact
   - Confidence
   - Effort
   - RICE Score
3. Use simple relative scoring, not fake precision.
4. Include a short rationale for each score.
5. Use exactly this markdown structure for each ranked item:

### Opportunity 1: <title>
- RICE Score: <value>
- Reach: <value and rationale>
- Impact: <value and rationale>
- Confidence: <value and rationale>
- Effort: <value and rationale>
- Why now: <1-2 sentences>
- Recommendation: <1 sentence>

Repeat that same structure for each opportunity, incrementing the number.
6. End with a short section titled '## Recommended Next Bets'.
7. Return markdown only.
""".strip()

    expected_output = (
        "Markdown with 4 to 6 ranked opportunities in a consistent parseable format using headings like "
        "'### Opportunity 1: <title>' and RICE-based scoring bullets."
    )

    task = Task(description=description, expected_output=expected_output, agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=is_verbose())
    result = crew.kickoff()
    return getattr(result, "raw", str(result)).strip()
