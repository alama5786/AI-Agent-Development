"""
manager.py  --  the MANAGER AGENT: decides which worker acts next.

Pattern: manager + workers (a "supervisor" multi-agent design).
    * Workers  : research_agent, coding_agent, reviewer_agent (each does one job)
    * Manager  : an LLM that reads the shared state and names the next worker
    * State    : the shared dict (state.py) the manager updates after every step

Typical run:  research -> coding -> review -> (needs_revision -> coding -> review)* -> finish
"""
from openai import OpenAI
from dotenv import load_dotenv
import os

from research_agent import research
from coding_agent import write_code
from reviewer_agent import review
from state import create_state


load_dotenv()


client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)


# Safety limit: how many times the Coding Agent may run (first draft included),
# so a picky reviewer cannot cause an endless loop.
MAX_REVISIONS = 3


def choose_worker(state):
    """Ask the LLM which worker should act next.

    Returns one lower-cased word: "research", "coding", "review" or "finish".
    The prompt shows the whole state and spells out the decision rules, so the
    manager's choice is guided rather than free-form.
    """

    prompt = f"""
You are the Manager Agent.

Your job is to decide which worker
should act NEXT.

Original Task:
{state["task"]}

Research:
{state["research"]}

Code:
{state["code"]}

Review:
{state["review"]}

History:
{state["history"]}

Revision Count:
{state["revision_count"]}

Maximum Revisions:
{MAX_REVISIONS}

Available workers:

research
coding
review
finish

Decision rules:

- If Research is empty, choose research.

- If Research exists and Code is empty, choose coding.

- If a Review exists with status
  "needs_revision" and the Revision count is below the maximum, choose coding.

- If Code exists and there is no Review, choose review.

- If the previous review requested
  revision and new code has been generated,  choose review again.

- If the latest Review status is
  "approved", choose finish.

- If the maximum revision count has
  been reached, choose finish.

Return ONLY one word:

research
coding
review
finish
"""

    response = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    # strip + lower so " Coding\n" still matches "coding".
    return (
        response
        .choices[0]
        .message
        .content
        .strip()
        .lower()
    )


def run_manager(task):
    """Run the whole multi-agent workflow for `task` and return the final state."""

    state = create_state(
        task
    )

    # Manager loop: choose a worker, run it, store its output in the state, repeat.
    while True:

        worker = choose_worker(
            state
        )

        print(
            f"\nManager selected: {worker}"
        )

        if worker == "research":

            # Worker 1: background notes -> state["research"].
            state["research"] = research(
                state["task"]
            )

            state["history"].append(
                "research"
            )

        elif worker == "coding":

            # Hard stop in code (not just in the prompt): if a review exists and the
            # revision limit is reached, do not write more code.
            if (
            state["review"]
            and state["revision_count"]
            >= MAX_REVISIONS
            ):

                print(
                "Maximum revisions reached."
                )

                break

            # Pass the reviewer's feedback (if any) so the code gets corrected.
            feedback = ""

            if state["review"]:

                feedback = state[
                "review"
                ].get(
                "feedback",
                ""
                )

            state["revision_count"] += 1

            # Worker 2: write (or revise) the code.
            state["code"] = write_code(
            state["task"],
            state["research"],
            feedback
            )

            # Clear the old review: the new code has not been reviewed yet, which
            # tells the manager to choose "review" next.
            state["review"] = ""

            state["history"].append(
            "coding"
            )

        elif worker == "review":

            # Worker 3: quality check -> {"status", "feedback"}.
            state["review"] = review(
                state["task"],
                state["code"]
            )

            state["history"].append(
                "review"
            )

        elif worker == "finish":

            # Approved (or limit reached): leave the loop.
            break

        else:

            # The LLM returned something that is not one of the four allowed words.
            raise ValueError(
                f"Unknown worker: {worker}"
            )

    return state
