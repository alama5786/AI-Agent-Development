"""
llm.py  --  the language models used by CrewAI (served locally by Ollama).

CrewAI uses LiteLLM naming: "<provider>/<model>", so "ollama/..." talks to the
Ollama server at http://localhost:11434.
"""
from crewai import LLM


# Model used by the three worker agents.
# NOTE: "qqwen3:4b" has a doubled "q" and is probably a typo for "qwen3:4b"
# (the manager below uses the correct name). Ollama has no model called
# "qqwen3:4b", so worker calls fail until the name is corrected.
llm = LLM(
    model="ollama/qqwen3:4b"
)


# Model used by the hierarchical MANAGER (delegates tasks and checks results).
manager_llm = LLM(
    model="ollama/qwen3:4b"
)
