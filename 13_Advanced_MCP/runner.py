"""
runner.py  --  entry point:  python3 runner.py

Connects to all MCP servers, shows the discovered tools, reads one user request,
runs the agent loop and prints the final answer.

IMPORTANT: the weather server is listed by its HTTP URL, so it must already be
running in another terminal:  python3 weather-mcp-server/server.py
The time server is a script path, so runner.py starts it itself (stdio).
"""
from openai import OpenAI
from dotenv import load_dotenv
import os
import asyncio


from mcp_manager import (
    create_tool_registry,
    close_servers
)

from planner import planner
from executor import execute_action
from loop import run_agent_loop

# Servers the agent can use. A .py path = launched automatically (stdio);
# an http URL = a server that must already be running.
servers = [
    "time-mcp-server/server.py",
    #"weather-mcp-server/server.py"
    "http://127.0.0.1:8000/mcp"
    
]

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def format_answer(state):
    """Ask the LLM to turn actions + observations into a natural final answer.

    Called by the loop when the planner returns FINISH.
    """

    prompt = f"""
The user asked:

{state["user_request"]}

Actions performed:

{state["actions"]}

Observations:

{state["observations"]}

Answer the user naturally.

Do not mention internal planning.
Do not mention state.
Do not mention tools.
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

    return response.choices[0].message.content.strip()


async def main():
    # Connect to every server and build the name -> client registry.
    clients, tool_registry = (
    await create_tool_registry(
        servers
    )
    )

    #client = await connect()

    #tools = await discover_tools(client)

    # Tool descriptions (name, description, schema) shown to the planner.
    tools = [
    entry["tool"]
    for entry in tool_registry.values()
    ]


    print()
    print("Available Tools")
    print("----------------")

    for tool in tools:
        print(tool.name)

    user_request = input("\nUser : ")

    # Run plan -> act -> observe until FINISH.
    state = await run_agent_loop(
    user_request,
    planner,
    execute_action,
    format_answer,
    tools,
    tool_registry
    )


    print()
    print("Final Answer:")
    print(state["final_answer"])

    # Close every server connection.
    await close_servers(clients)


if __name__ == "__main__":
    asyncio.run(main())
