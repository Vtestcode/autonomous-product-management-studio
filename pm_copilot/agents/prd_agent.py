"""PRD drafting agent."""

from __future__ import annotations

from crewai import Agent, Crew, LLM, Process, Task

from pm_copilot.config import get_model_name, get_temperature, is_verbose


def build_prd_agent() -> Agent:
    verbose = is_verbose()
    llm = LLM(model=get_model_name(), temperature=get_temperature())
    return Agent(
        role="PRDAgent",
        goal="Draft clear, implementation-friendly product requirement documents for selected opportunities.",
        backstory=(
            "You are a senior product manager known for writing practical PRDs that engineers, designers, and stakeholders can all use. "
            "You focus on clarity, scope, measurable goals, and unresolved questions."
        ),
        llm=llm,
        verbose=verbose,
        allow_delegation=False,
    )


def generate_prd(opportunity_title: str, opportunity_details: str, prd_template: str) -> str:
    agent = build_prd_agent()
    description = f"""
Draft a PRD in markdown for the following product opportunity.

Opportunity title:
{opportunity_title}

Opportunity details:
{opportunity_details}

Reference PRD template:
{prd_template}

Instructions:
1. Follow the structure of the template closely.
2. Tailor the PRD to the opportunity.
3. Include:
   - Problem statement
   - Context / background
   - Goals and success metrics
   - Scope (in scope / out of scope)
   - User stories
   - Acceptance criteria
   - Risks / dependencies
   - Open questions
4. Make the document realistic but concise.
5. Keep assumptions reasonable and grounded in the provided opportunity details.
6. Return markdown only.
""".strip()

    expected_output = "A complete markdown PRD that follows the supplied template and is tailored to the selected opportunity."

    task = Task(description=description, expected_output=expected_output, agent=agent)
    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=is_verbose())
    result = crew.kickoff()
    return getattr(result, "raw", str(result)).strip()
