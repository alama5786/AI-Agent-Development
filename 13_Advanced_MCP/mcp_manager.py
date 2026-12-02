"""
mcp_manager.py  --  manage MANY MCP servers at once through a tool registry.

New in this stage: the agent can use tools from several servers (time server over
stdio, weather server over HTTP, ...). The "registry" maps every tool name to the
client (server connection) that owns it, so the agent can call any tool by name
without knowing which server hosts it.

    tool_registry = { "get_weather": {"client": <Client>, "tool": <Tool info>}, ... }
"""
from mcp_client import (
    connect,
    disconnect,
    discover_tools,
    execute_tool
)


async def create_tool_registry(
    servers
):
    """Connect to every server in `servers` and build the tool registry.

    Args:
        servers: list of script paths or http URLs.
    Returns:
        (clients, tool_registry): the open connections (to close later) and the
        name -> {client, tool} dict.
    """

    clients = []

    tool_registry = {}

    for server in servers:

        # 1. open a connection to this server
        client = await connect(
            server
        )

        clients.append(client)

        # 2. ask it what tools it has
        tools = await discover_tools(
            client
        )

        # 3. register each tool under its name, remembering which client owns it
        #    (if two servers share a tool name, the later one wins)
        for tool in tools:

            tool_registry[
                tool.name
            ] = {
                "client": client,
                "tool": tool
            }

    return clients, tool_registry


async def close_servers(clients):
    """Close every connection opened by create_tool_registry()."""

    for client in clients:

        await disconnect(client)


async def run_tool(
    tool_registry,
    tool_name,
    arguments
):
    """Look up `tool_name` in the registry and run it on the right server.

    Raises:
        ValueError: if no server offers a tool with that name (for example when the
        LLM planner invents a tool name).
    """

    entry = tool_registry.get(
        tool_name
    )

    if entry is None:

        raise ValueError(
            f"Unknown tool: {tool_name}"
        )

    # Route the call to the client that owns this tool.
    return await execute_tool(
        entry["client"],
        tool_name,
        arguments
    )
