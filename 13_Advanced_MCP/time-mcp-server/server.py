"""
time-mcp-server/server.py  --  an MCP server offering three utility tools.

Tools: current_time, roll_dice, generate_password(length).
It runs over stdio: runner.py starts this file itself as a subprocess, so you do not
launch it manually. The docstring of each tool is what the planner LLM reads as the
tool's description, so keep them short and clear.
"""
from datetime import datetime

from fastmcp import FastMCP

# The name shown to clients when they connect.
mcp = FastMCP("Time Server")

# @mcp.tool() registers the function below as a callable MCP tool.
@mcp.tool()

def current_time():

    """Return the current date and time."""

    return datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )


import random

@mcp.tool()

def roll_dice():

    """Roll a six-sided dice."""

    return random.randint(1,6)

import secrets
import string

# `length: int = 12` becomes part of the tool's input schema, so the LLM knows it
# may pass a length (default 12).
@mcp.tool()

def generate_password(length: int = 12):

    """
    Generate a secure password.
    """

    # secrets (not random) gives cryptographically secure choices.
    alphabet = (
        string.ascii_letters
        + string.digits
        + string.punctuation
    )

    return "".join(
        secrets.choice(alphabet)
        for _ in range(length)
    )

# Start the server (stdio transport) when the file is launched.
if __name__ == "__main__":
    print("Starting MCP server..")
    mcp.run()
