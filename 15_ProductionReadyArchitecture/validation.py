"""
validation.py  --  check user input BEFORE it reaches the agents.

Never trust input: an empty or enormous task would waste slow, costly LLM calls.
Invalid input raises ValueError, which main.py catches and shows to the user.
"""


def validate_task(task):
    """Return the cleaned task text, or raise ValueError if it is not acceptable.

    Rules: must not be empty, surrounding spaces are removed, max 5000 characters.
    """

    # Catches "" (an empty string is falsy).
    if not task:

        raise ValueError(
            "Task cannot be empty."
        )

    task = task.strip()

    # Guard against huge prompts that would be slow or exceed the model's context.
    if len(task) > 5000:

        raise ValueError(
            "Task is too long."
        )

    return task
