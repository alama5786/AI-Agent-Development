"""
test_agent.py  --  the main script: runs the whole research agent.

Run:  python3 test_agent.py
Pipeline:  research_agent (plan -> search -> read -> note -> verify)
           -> collect verified notes -> generate_report (final structured report)
It can take a long time with a local model (many LLM calls).
"""
from agent import (
    research_agent,
    generate_report
)

from tools import (
    get_verified_research_notes
)


# The research question given to the agent.
request = (
    "Research the role of AI agents "
    "in software development. "
    "Identify major use cases, benefits, "
    "and limitations."
)


# Phase 1: the agent researches. Its findings are stored in tools.research_notes,
# so the returned text is not needed here.
research_agent(
    request,
    max_steps=100
)


# Phase 2: take only the findings that passed verification.
verified_notes = (
    get_verified_research_notes()
)


# Without verified findings there is nothing trustworthy to write about: stop.
if not verified_notes:

    print(
        "\nNo verified research findings "
        "were collected."
    )

    raise SystemExit



print(
    "\nVerified findings:",
    len(verified_notes)
)


# Phase 3: a final LLM call writes the report from the verified notes only.
report = generate_report(
    user_request=request,
    verified_notes=verified_notes
)


print("\n")
print("=" * 60)
print("FINAL RESEARCH REPORT")
print("=" * 60)
print("\n")

print(report)
