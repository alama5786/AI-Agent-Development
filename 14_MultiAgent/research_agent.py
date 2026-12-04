"""
research_agent.py  --  WORKER 1: the Research Agent.

Role: gather background knowledge (concepts, facts, examples) about the task so the
Coding Agent does not start from nothing. Each agent here is simply one LLM call with
a focused role prompt ("You are a Research Agent...").
"""
from openai import OpenAI
from dotenv import load_dotenv
import os


# Reads BASE_URL, API_KEY and MODEL from the .env file in this folder.
load_dotenv()


client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def research(task):
    """Return concise research notes (text) for `task`.

    The output is written for ANOTHER AI agent, not for a human, which is why the
    prompt asks for a short, useful summary.
    """

    prompt = f"""
You are a Research Agent.

Your job is to research the following task.

Task:
{task}

Provide:

1. Important concepts
2. Key facts
3. Relevant examples

Keep the response concise and useful
for another AI agent.
"""

    response = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content
