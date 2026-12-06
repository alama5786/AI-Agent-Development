"""
mcp_tools.py  --  bridges MCP and CrewAI.

CrewAI agents can only use CrewAI tools (functions decorated with @tool). This file
wraps an MCP tool call inside such a function, so the researcher can use the
"current_time" tool that lives on the MCP server (server.py).
"""
import asyncio

# @tool registers a normal Python function as a CrewAI tool.
from crewai.tools import tool

from mcp_client import (
    connect,
    execute_tool,
    disconnect
)


async def call_mcp_current_time():
    """Connect to the MCP server, call `current_time`, then disconnect."""

    client = await connect()

    try:

        result = await execute_tool(
            client,
            "current_time"
        )

        # MCP returns a list of content blocks; the first one holds the text.
        return result.content[0].text

    finally:

        # Always close the connection, even if the call failed.
        await disconnect(client)


# The tool name and the docstring are shown to the agent's LLM, which uses them to
# decide when to call it (the research task says to use "MCP Current Time").
@tool("MCP Current Time")
def mcp_current_time() -> str:
    """Get the current date and time from MCP."""

    # CrewAI calls tools as ordinary (synchronous) functions, while the MCP client
    # is async, so asyncio.run() runs the async work to completion and returns it.
    # Each call opens and closes its own MCP connection.
    return asyncio.run(
        call_mcp_current_time()
    )
