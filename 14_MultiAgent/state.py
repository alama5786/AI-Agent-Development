"""
state.py  --  the shared "whiteboard" that every agent reads from and writes to.

In a multi-agent system the agents never talk to each other directly. The manager
passes information between them through this one dict, so it is the single source
of truth about the job's progress.
"""


def create_state(task):
    """Create an empty shared state for a new task."""

    return {
        "task": task,            # what the user asked for
        "research": "",          # filled in by the Research Agent
        "code": "",              # filled in by the Coding Agent
        "review": "",            # filled in by the Reviewer Agent: {"status", "feedback"}
        "history": [],           # order in which workers have acted, e.g. ["research", "coding"]
        "revision_count": 0      # how many times the Coding Agent has run (limits endless fixes)
    }
