from openai import OpenAI
from dotenv import load_dotenv
import os
import asyncio

# The imports below belong to the OLD (day 9 style) loop and no longer work: they
# are not package-qualified and loop.py / state.py were replaced by the LangGraph
# version in graph.py. Only format_answer() below is still used (by graph.py).
# from agent.mcp_client import (
#     connect,
#     disconnect,
#     discover_tools
# )
#
# from agent.planner import planner
# from agent.executor import execute_action
# from agent.loop import run_agent_loop


load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


def format_answer(state):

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


# Legacy entry point of the old loop (use `python3 main.py` instead).
# async def main():
#
#     client = await connect()
#
#     tools = await discover_tools(client)
#
#     print()
#     print("Available Tools")
#     print("----------------")
#
#     for tool in tools:
#         print(tool.name)
#
#     user_request = input("\nUser : ")
#
#     state = await run_agent_loop(
#         user_request,
#         planner,
#         execute_action,
#         format_answer,
#         tools,
#         client
#     )
#
#     print()
#     print("Final Answer:")
#     print(state["final_answer"])
#
#     await disconnect(client)
#
#
# if __name__ == "__main__":
#     asyncio.run(main())
