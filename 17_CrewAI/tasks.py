"""
tasks.py  --  the jobs the crew must complete (CrewAI Tasks).

A Task = description (what to do) + expected_output (what a good result looks like)
+ agent (who does it). `context=[other_task]` feeds that task's output in as input,
which is how the research flows to the coder and the code flows to the reviewer.

Pipeline:  research_task -> coding_task -> review_task      (memory_task runs separately)
"""
from crewai import Task

from agents import (
    researcher,
    coder,
    reviewer
)


# Task 1 (researcher): explain agents AND call the MCP time tool.
# The first sentence introduces the user ("Aziz Alam") on purpose, so CrewAI memory
# stores the name and memory_task can recall it later.
research_task = Task(
    description=(
        "Hi. I am Aziz Alam.Remember that my name is Aziz Alam for future interactions."" Research autonomous AI agents. "
        "Explain the agent loop, tools, "
        "state and observations. "
        "Before completing the task, use "
        "the MCP Current Time tool and "
        "include the returned time."
    ),
    expected_output=(
        "A concise technical explanation "
        "including the current time "
        "obtained from the MCP tool."
    ),
    agent=researcher
)


# Task 2 (coder): write a simple agent-loop example from the research.
coding_task = Task(
    description=(
        "Using the research provided by "
        "the researcher, create a simple "
        "Python example of an AI agent loop."
    ),
    expected_output=(
        "A complete Python code example "
        "with a short explanation."
    ),
    agent=coder,
    # Gets the researcher's output as extra input.
    context=[
        research_task
    ]
)


# Task 3 (reviewer): review the coder's output.
review_task = Task(
    description=(
        "Review the Python code produced "
        "by the developer. Identify "
        "errors and suggest improvements."
    ),
    expected_output=(
        "A code review containing "
        "identified problems and "
        "recommended improvements."
    ),
    agent=reviewer,
    # Gets the coder's output as extra input.
    context=[
        coding_task
    ]
)

# Task 4 (used by memory_crew only): a recall test. No context is passed, so the
# agent can only answer from CrewAI memory (the name given in research_task).
memory_task = Task(
    description=(
        "What is the name of the person who "
        "introduced himself in our previous task?"
    ),
    expected_output=(
        "The name of the person."
    ),
    agent=researcher
)
