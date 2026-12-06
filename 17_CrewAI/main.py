"""
main.py  --  entry point:  python3 main.py   (run it from inside 17_CrewAI)

Runs two demos, one after the other:
    DEMO 1: the hierarchical crew (researcher -> coder -> reviewer, led by a manager).
    DEMO 2: the memory crew, which answers a question using what DEMO 1 stored.
"""
# `crew` is the 3-agent team; `memory_crew` is a 1-agent team used to test memory.
from crew import crew , memory_crew


def main():
    """Run both crews and print their results."""

    # kickoff() starts the crew: the manager hands each task to the right agent
    # and returns the output of the last task (the code review).
    result = crew.kickoff()

    print("\n")
    print("=" * 60)
    print("FINAL RESULT")
    print("=" * 60)
    print(result)
    print("\n")
    print("=" * 60)
    print("DEMO 2: CREWAI MEMORY")
    print("=" * 60)

    # Second crew: asks "what is the name of the person who introduced himself?".
    # It can only answer from CrewAI memory saved during the first run.
    memory_result = memory_crew.kickoff()

    print("\n")
    print("MEMORY RESULT")
    print("=" * 60)

    print(memory_result)


if __name__ == "__main__":
    main()
