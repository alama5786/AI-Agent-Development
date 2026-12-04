"""
reviewer_agent.py  --  WORKER 3: the Reviewer Agent.

Role: act as a quality gate. It checks the code and answers in JSON with a status:
    "approved"        -> the manager can finish
    "needs_revision"  -> the manager sends the feedback back to the Coding Agent
Returning JSON (not free text) lets the program branch on the status reliably.
"""
from openai import OpenAI
from dotenv import load_dotenv
import json
import os


load_dotenv()


client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def review(
    task,
    code
):
    """Review `code` against `task` and return a dict {"status", "feedback"}."""

    # The prompt fixes the exact JSON shape so the reply can be parsed with json.loads.
    prompt = f"""
You are a Reviewer Agent.

Review the following Python solution.

Task:
{task}

Solution:
{code}

Check:

1. Correctness
2. Python syntax
3. Logic
4. Missing issues
5. Possible improvements

Return ONLY valid JSON.

Use exactly this format:

{{
    "status": "approved",
    "feedback": "The solution is correct."
}}

OR:

{{
    "status": "needs_revision",
    "feedback": "Explain what needs to be changed."
}}

Use "approved" only when the solution
is acceptable.

Use "needs_revision" when the solution
requires a correction.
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

    result = (
        response
        .choices[0]
        .message
        .content
        .strip()
    )

    # Convert the JSON text to a Python dict. This raises an error if the model adds
    # extra text (such as code fences), so the prompt insists on "ONLY valid JSON".
    return json.loads(result)
