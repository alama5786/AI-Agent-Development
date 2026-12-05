"""
workers/coding_agent.py  --  WORKER 2: the Coding Agent.

Writes Python code from the task and research notes. When the Reviewer asked for
changes, the feedback is passed in so the agent revises its earlier solution.
"""
from llm import call_llm

def write_code(
    task,
    research,
    feedback=""
):
    """Return a short explanation plus complete Python code (as text).

    Args:
        task:     the original user request.
        research: notes from the Research Agent.
        feedback: the Reviewer's comments from the last attempt ("" on the first try).
    """

    # With empty feedback the model just writes fresh code; with feedback it must fix it.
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

    response = call_llm(
            messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response
