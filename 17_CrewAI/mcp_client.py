"""
mcp_client.py  --  small helper functions to talk to an MCP server with FastMCP.

Same helpers as in earlier days: connect, disconnect, discover tools, execute a tool.
"""
from fastmcp import Client


async def connect():

    """
    Connect to the MCP Server.
    """

    # Passing a .py path makes FastMCP start that script as a subprocess and talk to
    # it over stdio. The path is relative, so run the program from 17_CrewAI.
    client = Client("server.py")

    # Open the connection manually (equivalent to `async with client:`).
    await client.__aenter__()

    print("Connected to MCP Server.")

    return client


async def disconnect(client):

    """
    Close the MCP connection.
    """

    # Matching close for the manual __aenter__ above; stops the server subprocess.
    await client.__aexit__(
        None,
        None,
        None
    )


async def discover_tools(client):

    """
    Retrieve all tools from the server.
    """

    # Returns tool objects (name, description, input schema). Not used by the crew
    # in this folder, but kept for completeness.
    tools = await client.list_tools()

    return tools


async def execute_tool(
    client,
    tool_name,
    arguments=None
):

    """
    Execute a tool.
    """

    # Default to "no arguments" so tools like current_time can be called by name.
    if arguments is None:

        arguments = {}

    result = await client.call_tool(

        tool_name,

        arguments

    )

    return result
