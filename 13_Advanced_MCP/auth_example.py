"""
auth_example.py  --  a tiny example of token-based authentication for MCP servers.

Idea: a server should only serve callers who present the secret token it expects.
The expected token is read from the MCP_TOKEN environment variable (never hard-code
secrets). Not wired into the servers or the agent yet; it is a building block.
"""
import os  

# Secret the server expects (None if MCP_TOKEN is not set).
EXPECTED_TOKEN = os.getenv(
    "MCP_TOKEN"
)

def authenticate(token):
    """Return True if `token` matches the expected token, otherwise raise PermissionError."""
    if token!= EXPECTED_TOKEN:
        raise PermissionError (
            "Authnetication Failed"
        )
    return True
