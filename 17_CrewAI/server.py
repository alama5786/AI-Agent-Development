"""
server.py  --  the MCP tool server (FastMCP, stdio transport).

Started automatically by mcp_client.connect() as a subprocess. It offers three tools.
The crew only uses `current_time`; the other two are carried over from earlier days.
"""
from datetime import datetime

from fastmcp import FastMCP

# Server name shown to clients.
mcp = FastMCP("Time Server")

# @mcp.tool() publishes the function as an MCP tool; the docstring becomes its
# description and the type hints become its input schema.
@mcp.tool()

def current_time():

    """Return the current date and time."""

    # Format: day-month-year hour:minute:second.
    return datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )


import random

@mcp.tool()

def roll_dice():

    """Roll a six-sided dice."""

    # Random whole number from 1 to 6 (inclusive).
    return random.randint(1,6)

import secrets
import string

@mcp.tool()

def generate_password(length: int = 12):

    """
    Generate a secure password.
    """

    # Letters, digits and punctuation to pick from.
    alphabet = (
        string.ascii_letters
        + string.digits
        + string.punctuation
    )

    # `secrets` (not `random`) gives cryptographically secure choices.
    return "".join(
        secrets.choice(alphabet)
        for _ in range(length)
    )

if __name__ == "__main__":
    print("Starting MCP server..")
    # Default transport is stdio: it waits for a client to talk to it.
    mcp.run()
