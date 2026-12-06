"""
crew.py  --  assembles the agents and tasks into two Crews.

    crew        : researcher + coder + reviewer, run with Process.hierarchical,
                  meaning a MANAGER LLM decides who does each task and checks the result.
    memory_crew : one agent that answers a question from stored memory.

Both crews use memory=True with a local Ollama embedding model (nomic-embed-text),
so facts from one run (for example the user's name) can be recalled later.
"""
# Memory is imported but not used directly (memory=True below turns it on).
from crewai import Crew, Process, Memory

# The three team members (see agents.py).
from agents import (
    researcher,
    coder,
    reviewer
)

# The jobs they must do (see tasks.py).
from tasks import (
    research_task,
    coding_task,
    review_task,
	memory_task
    )

# The model the MANAGER uses to delegate work (see llm.py).
from llm import manager_llm


# Crew 1: the main team.
crew = Crew(agents=[
        researcher,
        coder,
        reviewer
    ],
    # Order of the tasks; later tasks receive earlier outputs through `context`.
    tasks=[
        research_task,
        coding_task,
        review_task
    ],
    # hierarchical = a manager agent delegates and validates (needs manager_llm).
    # The alternative, Process.sequential, would just run tasks in list order.
    process=Process.hierarchical,
    manager_llm=manager_llm,
    # Turn on short/long-term memory stored with vector embeddings.
    memory=True,
    # Embeddings come from the local Ollama server instead of OpenAI.
         embedder={
        "provider": "ollama",
        "config": {
            "model_name": "nomic-embed-text",
            "url": "http://localhost:11434/api/embeddings"
        }
    },

    # verbose=True prints each agent's thinking and tool use to the terminal.
    verbose=True)



# Crew 2: a tiny team used to prove memory works across crews.
memory_crew = Crew(
    agents=[researcher],
    tasks=[memory_task],
    memory=True,
    # Same embedder as above so it reads the same stored memories.
     embedder={
        "provider": "ollama",
        "config": {
            "model_name": "nomic-embed-text",
            "url": "http://localhost:11434/api/embeddings"
        }
    },

    verbose=True
)
