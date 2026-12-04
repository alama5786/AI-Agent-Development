"""
coding_agent.py  --  WORKER 2: the Coding Agent.

Role: write Python code for the task using the research notes. If the Reviewer has
asked for changes, the feedback is passed in and the agent revises its earlier code.
This write -> review -> revise cycle is what makes the system self-correcting.
"""
from openai import OpenAI
from dotenv import load_dotenv
import os


load_dotenv()


client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def write_code(
    task,
    research,
    feedback=""
):
    """Return a short explanation plus complete Python code (as text).

    Args:
        task:     the original user request.
        research: notes from the Research Agent.
        feedback: the Reviewer's comments from the previous attempt
                  (empty string on the first attempt).
    """

    # The feedback section is empty on the first run; when present, the rule below
    # tells the model to fix those problems.
    prompt = f"""
You are a Coding Agent.

Write or revise Python code based on
the task and research.

Task:
{task}

Research:
{research}

Previous Reviewer Feedback:
{feedback}

If reviewer feedback is provided,
correct the identified problems.

Return:

1. Short explanation
2. Complete Python code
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
