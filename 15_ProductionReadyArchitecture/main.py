"""
main.py  --  entry point:  python3 main.py

Asks for a task, runs the manager, prints the research, code and review, then shows
the permission demo. Invalid input (empty / too long) is reported without a crash.
"""
from agent.manager import run_manager

from permissions import (
    demonstrate_permissions
)



def main():
    """Read a task, run the multi-agent workflow and print the results."""

    print("=" * 50)
    print(" INTELLIGENT MULTI-AGENT SYSTEM")
    print("=" * 50)

    task = input(
        "\nEnter your task: "
    )
    try:

        # The manager validates the task, then coordinates the three workers.
        state = run_manager(
        task
        )

    except ValueError as e:

        # Raised by validation.validate_task for bad input.
        print(
        f"\nValidation error: {e}"
        )

        # Stop only when validation failed; otherwise continue and print results.
        return

    # Print what each agent produced (from the shared state).
    print("\n" + "=" * 50)
    print(" RESEARCH")
    print("=" * 50)
    print(state["research"])

    print("\n" + "=" * 50)
    print(" CODE")
    print("=" * 50)
    print(state["code"])

    print("\n" + "=" * 50)
    print(" REVIEW")
    print("=" * 50)
    print(state["review"])

    demonstrate_permissions()


if __name__ == "__main__":
    main()
