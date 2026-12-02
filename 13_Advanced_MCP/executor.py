"""
executor.py  --  the "hands" of the agent: runs the action chosen by the planner.

The planner only decides; this module performs the call through the tool registry
and turns the MCP result into plain text for the state.
"""
from mcp_manager import run_tool


async def execute_action(
    action,
    state,
    tool_registry
):
    """Run one planner action and return the tool's text output.

    Args:
        action:        dict {"tool": name, "arguments": {...}} from the planner.
        state:         agent state (unused here, kept so every executor has the same signature).
        tool_registry: name -> {client, tool} mapping from mcp_manager.
    """

    tool_name = action["tool"]

    # "arguments" is optional; default to no arguments.
    arguments = action.get(
        "arguments",
        {}
    )

    result = await run_tool(
        tool_registry,
        tool_name,
        arguments
    )

    # MCP results carry a list of content blocks; the first holds the text.
    if hasattr(result, "content"):

        if result.content:

            return result.content[0].text

    return str(result)
