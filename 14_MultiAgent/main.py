"""
main.py  --  entry point of the multi-agent system:  python3 main.py

Asks for a task, hands it to the manager, then prints what each agent produced:
the research notes, the final code and the reviewer's verdict.
"""
from manager import run_manager


def main():
    """Read a task, run the multi-agent workflow and print the three outputs."""

    print("=" * 50)
    print(" INTELLIGENT MULTI-AGENT SYSTEM")
    print("=" * 50)

    task = input(
        "\nEnter your task: "
    )

    # The manager coordinates research -> coding -> review (with revisions).
    state = run_manager(
        task
    )

    # Show each agent's contribution from the shared state.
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


if __name__ == "__main__":
    main()
