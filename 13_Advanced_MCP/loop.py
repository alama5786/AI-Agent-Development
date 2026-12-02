"""
loop.py  --  the agent loop: PLAN -> ACT -> OBSERVE -> repeat.

Each round the planner looks at the state and returns the next action (a tool name
plus arguments) or FINISH. We run the tool, store what happened, and go again until
the planner says FINISH or max_steps is reached.
"""
from state import (
    create_state,
    add_action,
    record_observation,
    next_step,
    can_continue,
    finish
)


async def run_agent_loop(
    user_request,
    planner,
    execute_action,
    format_answer,
    tools,
    tool_registry
):
    """Run the agent on `user_request` and return the final state.

    planner, execute_action and format_answer are passed in as functions
    (dependency injection) so the loop does not depend on how they work.
    `tools` is the list of tool descriptions shown to the planner;
    `tool_registry` is used by the executor to find the right server.
    """
    state = create_state(user_request)
    while can_continue(state):
        
        # PLAN: the LLM chooses the next action as JSON.
        action = planner(
            state,
            tools
        )

        print(
            "Planner Selected:",
            action
        )

        # FINISH is a pseudo-tool meaning "the request is fully answered".
        if action["tool"] == "FINISH":

            answer = format_answer(
                state
            )

            finish(
                state,
                answer
            )

            break

        # ACT: run the tool on whichever MCP server owns it.
        observation = await execute_action(
            action,
            state,
            tool_registry
        )

        # OBSERVE: remember what was done and what came back.
        add_action(
            state,
            action
        )

        record_observation(
            state,
            action,
            observation
        )

        next_step(
            state
        )

    return state
