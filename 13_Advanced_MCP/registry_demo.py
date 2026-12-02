"""
registry_demo.py  --  test the tool registry WITHOUT any LLM.

Run:  python3 registry_demo.py
It connects to two servers, lists every discovered tool and calls get_weather once.
Use it to check your MCP servers before running the full agent (runner.py).
If you switch the weather server to HTTP, start it first and use its URL below.
"""
import asyncio

from mcp_manager import (
    create_tool_registry,
    close_servers,
    run_tool
)


async def main():

    # Server scripts are launched as stdio subprocesses.
    servers = [
        "time-mcp-server/server.py",
        "weather-mcp-server/server.py"
    ]

    clients, tool_registry = (
        await create_tool_registry(
            servers
        )
    )

    # try/finally guarantees the servers are closed even if a call fails.
    try:

        print("\nAvailable Tools")
        print("----------------")

        # One line per tool, regardless of which server owns it.
        for tool_name in tool_registry:
            print(tool_name)

        result = await run_tool(
            tool_registry,
            "get_weather",
            {"city": "Delhi"}
        )

        print("\nTool Result:")
        print(result)

    finally:

        await close_servers(
            clients
        )


if __name__ == "__main__":
    asyncio.run(main())
