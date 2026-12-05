"""
agent/manager.py  --  the MANAGER AGENT: decides which worker acts next.

Same manager + workers design as day 14, now production-ready:
    * all LLM calls go through llm.call_llm (retries, timeout, logging)
    * settings come from config.py (MAX_REVISIONS) instead of being hard-coded
    * the task is validated first (validation.py)
    * progress is logged (logger.py)
Flow: research -> coding -> review -> (needs_revision -> coding -> review)* -> finish
"""
from llm import call_llm
from validation import (
    validate_task
)

from logger import logger

from workers.research_agent import research
from workers.coding_agent import write_code
from workers.reviewer_agent import review
from agent.state import create_state


# Maximum number of Coding Agent runs (safety limit, set in .env / config.py).
from config import (
    MAX_REVISIONS
)



def choose_worker(state):
    """Ask the LLM which worker should act next.

    Returns one lower-cased word: "research", "coding", "review" or "finish".
    The prompt shows the whole state and spells out the decision rules.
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
    # All model calls go through llm.call_llm (retries, timeout, logging).
    response = call_llm(
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    # strip + lower so " Coding\n" still matches "coding".
    return response.strip().lower()
    


def run_manager(task):
    """Run the whole multi-agent workflow for `task` and return the final state.

    Raises ValueError for invalid input (empty or too long task).
    """
    # Reject bad input before any slow LLM call is made.
    task = validate_task(task)
    state = create_state(
        task
    )
    logger.info(
    f"Starting manager for task: {task}"
    )


    # Manager loop: choose a worker, run it, save its output in the state, repeat.
    while True:

        worker = choose_worker(
            state
        )
        logger.info(
    f"Manager selected: {worker}"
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

            # Worker 2: write or revise code.
            # The limit must apply even when there is no review yet. Otherwise a
            # manager that keeps answering "coding" (the review is cleared after
            # every coding run) would loop forever.
            if (
            state["revision_count"]
            >= MAX_REVISIONS
            ):

                print(
                "Maximum revisions reached."
                )
                logger.warning(
        f"Maximum steps reached: {MAX_REVISIONS}"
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

            state["code"] = write_code(
            state["task"],
            state["research"],
            feedback
            )

            # Clear the old review: the new code is unreviewed, so the manager
            # should choose "review" next.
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
            logger.info(
            "Manager finished the workflow."
            )

            break

        else:

            # The LLM answered with something that is not one of the four workers.
            raise ValueError(
                f"Unknown worker: {worker}"
            )

    return state