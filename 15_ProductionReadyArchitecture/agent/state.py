"""
agent/state.py  --  the shared state ("whiteboard") for one task.

The manager is the only code that changes it; every worker's result is saved here.
"""


def create_state(task):
    """Create an empty shared state for a new task."""

    return {
        "task": task,            # what the user asked for (already validated)
        "research": "",          # notes from the Research Agent
        "code": "",              # code from the Coding Agent
        "review": "",            # Reviewer verdict: {"status", "feedback"}
        "history": [],           # order in which workers acted
        "revision_count": 0      # number of Coding Agent runs (limits endless fixes)
    }
