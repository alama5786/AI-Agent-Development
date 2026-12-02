"""
mcp_client.py  --  thin wrapper around ONE FastMCP client connection.

Four small async helpers hide the connection details:
    connect -> discover_tools -> execute_tool -> disconnect
`server` can be a path to a Python server script (started as a local subprocess over
stdio) or an http URL of a server that is already running (e.g. http://127.0.0.1:8000/mcp).
"""
from fastmcp import Client


async def connect(server):
    """Open a session with one MCP server and return the connected client."""

    # FastMCP infers the transport: a .py path -> stdio subprocess, an http URL -> HTTP.
    client = Client(server)

    # Enter the async context manually so the session stays open across calls;
    # disconnect() closes it later.
    await client.__aenter__()

    print(
        f"Connected to: {server}"
    )

    return client


async def disconnect(client):
    """Close the session opened by connect()."""

    # (None, None, None) = "leaving normally, no exception".
    await client.__aexit__(
        None,
        None,
        None
    )


async def discover_tools(client):
    """Ask the server which tools it offers (name, description, input schema)."""

    return await client.list_tools()


async def execute_tool(
    client,
    tool_name,
    arguments=None
):
    """Call `tool_name` on the server with a dict of `arguments`."""

    # Tools without parameters get an empty dict.
    if arguments is None:
        arguments = {}

    return await client.call_tool(
        tool_name,
        arguments
    )
