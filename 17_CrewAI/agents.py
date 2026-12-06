"""
agents.py  --  the three team members (CrewAI Agents).

An Agent is defined by a role (job title), a goal (what it tries to achieve) and a
backstory (personality / expertise). CrewAI turns these into the system prompt.
Only the researcher gets a tool: the MCP "current time" tool.
"""
from crewai import Agent

# The Ollama model every worker agent uses (see llm.py).
from llm import llm

# A CrewAI tool that calls the MCP server (see mcp_tools.py).
from mcp_tools import (
    mcp_current_time
)



# Agent 1: gathers information and may call the time tool.
researcher = Agent(
    role="AI Researcher",
    goal=(
        "Research AI agent concepts "
        "and provide accurate information."
    ),
    backstory=(
        "You are an AI researcher "
        "specialized in AI agents."
    ),
    llm=llm,
    # Tools the agent is allowed to use; the task text tells it when to use them.
	    tools=[
        mcp_current_time
    ],

    # Print the agent's reasoning and actions.
    verbose=True
)


# Agent 2: turns the research into working Python code (no tools).
coder = Agent(
    role="Python Developer",
    goal=(
        "Create clear and correct "
        "Python code based on research."
    ),
    backstory=(
        "You are an experienced Python "
        "developer who writes clean and "
        "practical code."
    ),
    llm=llm,
    verbose=True
)


# Agent 3: checks the code and lists problems and improvements (no tools).
reviewer = Agent(
    role="Code Reviewer",
    goal=(
        "Review generated code "
        "and identify problems."
    ),
    backstory=(
        "You are a senior Python reviewer "
        "focused on correctness and quality."
    ),
    llm=llm,
    verbose=True
)
