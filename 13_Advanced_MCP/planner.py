"""
planner.py  --  the agent's decision maker.

Every loop round the LLM is shown the request, the actions already done, their
observations and the tools (with their INPUT SCHEMA). It must answer with JSON:
    {"tool": "<name>", "arguments": {...}}     or     {"tool": "FINISH", "arguments": {}}
Because tool arguments are now part of the answer, the agent can call tools such as
get_weather(city="Delhi") instead of only no-argument tools.
"""
from openai import OpenAI
from dotenv import load_dotenv
import json
import os


# Reads BASE_URL, API_KEY and MODEL from the .env file in this folder.
load_dotenv()


client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def build_tool_descriptions(tools):
    """Format tool objects as text (name, description, input schema) for the prompt.

    The input schema tells the LLM which arguments each tool needs and their types.
    """

    descriptions = ""

    for tool in tools:

        descriptions += f"""
Tool:
{tool.name}

Description:
{tool.description}

Input Schema:
{tool.input_schema}

----------------------------
"""

    return descriptions


def planner(
    state,
    tools
):
    """Ask the LLM for the next action and return it as a Python dict."""

    tool_descriptions = (
        build_tool_descriptions(tools)
    )

    # The rules stop repeats and force machine-readable JSON output.
    prompt = f"""
You are an AI Planner.

Your job is to decide ONLY the
next action.

User Request:

{state["user_request"]}

Completed Actions:

{state["actions"]}

Previous Observations:

{state["observations"]}

Available Tools:

{tool_descriptions}

Rules:

1. Choose only ONE next action.

2. Never repeat an action that has
   already been completed.

3. Use the observations to decide
   what is still required.

4. If the user's request has been
   completely satisfied, return FINISH.

5. Return ONLY valid JSON.

6. Do not explain your answer.

Use exactly this format:

{{
    "tool": "tool_name",
    "arguments": {{
        "argument_name": "argument_value"
    }}
}}

For FINISH, return:

{{
    "tool": "FINISH",
    "arguments": {{}}
}}

Next Action:
"""

    response = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=[
            {
                "role": "system",
                "content": "You are an AI planner."
            },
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

    # Parse the JSON reply. This raises an error if the model adds extra text
    # (for example code fences), so keep the prompt strict.
    return json.loads(result)
