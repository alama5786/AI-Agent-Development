"""
permissions.py  --  least-privilege rules: which agent may use which tool.

Idea: an agent should only get the tools its job needs (for example the coding agent
must not call a weather tool). TOOL_PERMISSIONS is an allow-list; anything not
listed is denied.

Note: in this project it is a DEMONSTRATION. is_tool_allowed() is not yet called
when an agent uses a tool; demonstrate_permissions() only prints example checks.
"""

# agent name -> set of tool names it is allowed to use.
TOOL_PERMISSIONS = {

    "research": {
        "get_weather",
        "read_file"
    },

    "coding": {
        "read_file"
    },

    "review": {
        "read_file"
    },

    "manager": {
        "get_weather",
        "read_file"
    }
}


def is_tool_allowed(
    agent_name,
    tool_name
):
    """Return True if `agent_name` is allowed to use `tool_name`.

    Unknown agents get an empty set, so they are denied everything (deny by default).
    """

    allowed_tools = (
        TOOL_PERMISSIONS.get(
            agent_name,
            set()
        )
    )

    return (
        tool_name in allowed_tools
    )

def demonstrate_permissions():
    """Print a small ALLOWED / DENIED table for a few example (agent, tool) pairs."""

    examples = [
        ("research", "read_file"),
        ("coding", "get_weather"),
        ("review", "read_file"),
        ("manager", "get_weather")
    ]

    print("\nPermission Demonstration")
    print("-" * 30)

    for agent_name, tool_name in examples:

        allowed = is_tool_allowed(
            agent_name,
            tool_name
        )

        # {:10} and {:12} pad the names so the columns line up.
        print(
            f"{agent_name:10} -> "
            f"{tool_name:12} : "
            f"{'ALLOWED' if allowed else 'DENIED'}"
        )
