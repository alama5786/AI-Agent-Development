"""
workers/research_agent.py  --  WORKER 1: the Research Agent.

Gathers concepts, facts and examples about the task for the Coding Agent.
It uses the shared call_llm() (retries, logging, timeout) instead of its own client.
"""
#from openai import OpenAI
#from dotenv import load_dotenv
#import os


#load_dotenv()


#client = OpenAI(
 #   base_url=os.getenv("BASE_URL"),
#    api_key=os.getenv("API_KEY")
#)
# (The commented-out lines above are the old per-file client; llm.py replaced it.)

from llm import call_llm
def research(task):
    """Return concise research notes (text) for `task`, written for another AI agent."""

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

    response = call_llm(
                messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response
