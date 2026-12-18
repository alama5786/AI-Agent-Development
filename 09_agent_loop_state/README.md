# Day 09: The Agent Loop (Plan, Act, Observe, Repeat) with State

**Theme:** upgrade the single-shot agent to a **loop** that can do **multi-step** requests, remembering what it has done in a **state** object.

## 1. Pitch

> "On day 9 I built a real agent loop. Instead of one tool call, the agent repeats: the planner looks at the state (request, actions so far, observations) and picks the next tool, or says `FINISH`. The executor runs the tool on the MCP server, and the result is saved into the state. A `max_steps` limit prevents infinite loops. When the planner says `FINISH`, an LLM writes the final answer from the collected observations."

## Explained Simply (for everyone, even kids)

**The idea:** some jobs need **more than one step**, like "make a password **and** tell me the time". A real agent keeps going, step by step, until the whole job is finished.

**How:** the program keeps a **notebook** (the "state") of what it has done. Each round it asks the AI: *"Looking at the notebook, what is the next step? Or are we done?"* It does that step, writes the result in the notebook, and repeats. A safety limit stops it from going forever.

**Everyday picture:** following a recipe. Do a step, tick it off, look at what is left, and stop when the dish is ready.

```mermaid
flowchart TD
    A["🧑 You give a job"] --> B["📓 Open a fresh notebook"]
    B --> C{"Done, or too many steps?"}
    C -- "keep going" --> D["🤖 AI: what is the next step?"]
    D --> E{"Is the job finished?"}
    E -- "no" --> F["🛠️ Do the step with a helper"]
    F --> G["✍️ Write the result in the notebook"]
    G --> C
    E -- "yes: FINISH" --> H["🤖 AI writes the final answer"]
    C -- "step limit hit" --> H
    H --> I["🖥️ You read the answer"]
```

| Word | What it means |
|---|---|
| **Agent** | A program that can plan, act and check its own progress |
| **State** | The notebook that remembers what has happened |
| **Observation** | What a helper reported back |
| **Loop** | Doing the same cycle again and again |

## Architecture and Workflow

### Architecture

```
┌────────────────────────────── AGENT PROCESS ──────────────────────────────┐      ┌──── MCP SERVER ────┐
│                                                                            │      │ server.py          │
│  runner.py  (entry: connect, discover, input, run loop, print)             │      │ current_time       │
│      │                                                                     │      │ roll_dice          │
│      ▼                                                                     │      │ generate_password  │
│  loop.py  run_agent_loop()  ◄── the HEART                                  │      └─────────▲──────────┘
│      │ reads / writes                                                      │                │
│      ▼                                                                     │                │
│  state.py  { request, actions[], observations[], step, finished, answer }  │                │
│      ▲            ▲                    ▲                                   │                │
│      │            │                    │                                   │                │
│  planner.py   executor.py ─► mcp_client.py ─────────────────────────────────┼────────────────┘
│  (LLM picks   (runs the tool)                                              │
│   next tool                                                                │
│   or FINISH)          format_answer() ─► LLM writes the final reply        │
└────────────────────────────────────────────────────────────────────────────┘
```

Planner and executor are **passed into** the loop (dependency injection), so the loop never knows how they work.

### Workflow

```mermaid
flowchart TD
    S["create_state(request)"] --> C{"can_continue? not finished and step below max_steps"}
    C -- no --> END["return state"]
    C -- yes --> P["planner(state, tools) returns tool name or FINISH"]
    P --> F{"FINISH?"}
    F -- yes --> A["format_answer(state) then finish(state)"] --> END
    F -- no --> X["execute_action: call tool on MCP server"]
    X --> R["add_action and record_observation"]
    R --> N["next_step"] --> C
```

### Example trace: "generate a password and tell me the time"

| Step | Planner returns | Observation stored |
|---|---|---|
| 1 | `generate_password` | `aB3$...` |
| 2 | `current_time` | `2026-11-28 10:15:00` |
| 3 | `FINISH` | `format_answer` writes the reply |

### Build it yourself (6 steps)

1. Copy `server.py` and `mcp_client.py` from day 8.
2. Write `state.py` first: a dict plus `create_state`, `add_action`, `record_observation`, `next_step`, `can_continue`, `finish`. Test it with `test_state.py` (no LLM needed).
3. Write `executor.py`: call `execute_tool`, return `result.content[0].text`.
4. Write `planner.py`: put request, actions, observations and tool descriptions in the prompt, and require "tool name or FINISH".
5. Write `loop.py` as `while can_continue(state):` plan, act, record, step.
6. Write `runner.py` to connect, discover, call `run_agent_loop` and print `state["final_answer"]`.

```python
while can_continue(state):
    action = planner(state, tools)
    if action == "FINISH":
        finish(state, format_answer(state)); break
    obs = await execute_action(action, state, client)
    add_action(state, action); record_observation(state, action, obs); next_step(state)
```

## 2. Layout

```
09_agent_loop_state/agent/
│   ├── runner.py          entry point
│   ├── loop.py            run_agent_loop(): the heart
│   ├── planner.py         planner(): decides next action or FINISH
│   ├── executor.py        execute_action(): runs a tool via MCP
│   ├── mcp_client.py      connect / disconnect / discover / execute (same as day 8)
│   ├── server.py          FastMCP tools (same as day 8)
│   ├── state.py           the agent's memory + helpers
│   ├── test_state.py      exercises state.py without an LLM
│   └── .env
```

## 3. Flow

```
runner.main()
  ├─ connect() -> mcp
  ├─ discover_tool(mcp) -> tools
  ├─ input("User:")
  └─ run_agent_loop(request, planner, execute_action, format_answer, tools, mcp)
        state = create_state(request)
        while can_continue(state):             # not finished AND step < max_steps
            action = planner(state, tools)     # LLM: next tool name or FINISH
            if action == "FINISH":
                finish(state, format_answer(state)); break
            observation = await execute_action(action, state, mcp)
            add_action(state, action)
            record_observation(state, action, observation)
            next_step(state)
        return state
  print(state["final_answer"]); disconnect(mcp)
```

**Example:** "generate a password and tell me the time"
- Step 1: planner returns `generate_password`, observation `aB3$...`
- Step 2: planner returns `current_time`, observation `2026-...`
- Step 3: planner returns `FINISH`, so `format_answer` writes the reply

## 4. `state.py` reference

State dict: `user_request, current_step, max_steps (default 5), actions[], observations[], finished, final_answer`.

| Function | Purpose |
|---|---|
| `create_state(request, max_steps=5)` | Build a fresh state |
| `add_action(state, action)` | Log which tool was called |
| `record_observation(state, action, observation)` | Save step number, tool and result |
| `next_step(state)` | Increment the step counter |
| `can_continue(state)` | `True` while unfinished and under the step limit |
| `finish(state, answer)` | Store the final answer and mark finished |

## 5. Other modules

- **`planner.py`:** `build_tool_descriptions(tools)` formats the tool list. `planner(state, tools)` builds a prompt with the request, completed actions, observations and tools. The rules say: choose only one action, never repeat, use observations, return `FINISH` when done, and return only the tool name.
- **`executor.py`:** calls `execute_tool` and unwraps the MCP result to plain text (`result.content[0].text`).
- **`loop.py`:** takes `planner`, `execute_action` and `format_answer` as **parameters** (dependency injection), so they can be swapped or mocked.
- **`runner.py`:** wires everything together and defines `format_answer(state)`, an LLM call that writes the final reply and must not mention tools or planning.

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. New words today: a **dictionary** `{ "label": value }` (a form with labelled boxes), a **list** `[ ... ]` (a numbered row), and `state["actions"]` (open the box labelled *actions* on the form called `state`).

**Big idea:** until now the agent did **one** thing per question. Now it works in a **loop**: *decide, do, write down the result, decide again*, until the job is done. The notebook it writes in is called the **state**. All files are inside the `agent/` folder.

### `state.py`: the notebook (a form with boxes)

```python
def create_state(user_request, max_steps=5):
    return {
        "user_request": user_request,
        "current_step": 0,
        "max_steps": max_steps,
        "actions": [],
        "observations": [],
        "finished": False,
        "final_answer": ""
    }
```

A fresh form with seven boxes:

| Box | Plain meaning |
|---|---|
| `user_request` | What you asked |
| `current_step` | Which round we are in (starts at 0) |
| `max_steps` | Safety limit: stop after 5 rounds, so a confused AI cannot loop forever |
| `actions` | Helpers already used, in order (empty list `[]` at the start) |
| `observations` | What each helper returned |
| `finished` | `True` once the job is done |
| `final_answer` | The reply shown to you |

The other jobs each change one box:
- `add_action(state, action)`: write a helper's name at the end of `actions` (`append`).
- `record_observation(state, action, observation)`: write a note with the step number, the helper and its result.
- `next_step(state)`: add 1 to `current_step` (`+=1`).
- `can_continue(state)`: answers **True only if** the job is **not** finished **and** the step count is below the limit.
- `finish(state, answer)`: store the answer and set `finished` to `True`.

### `test_state.py`

Plays one pretend round with no AI: create a state for "Generate password and tell me current time", add the action, record a fake result, move on, finish, and print the form after each phase. Handy to *see* the notebook change.

### `server.py` and `mcp_client.py`

Identical to Day 8: the shop (time, dice, password) and the shopping assistant (`connect`, `discover_tool`, `execute_tool`, `disconnect`).

### `planner.py`: the decision maker

```python
def planner(state, tools):
    ...prompt with: User request, Completed Actions, Previous Observations, Available tools, Rules...
    return response.choices[0].message.content.strip()
```

- It shows the AI **everything known so far**: your request, what is done, what the helpers returned, and the menu.
- The **rules** in the prompt matter: pick only one next action, **never repeat** a finished action, use the results to see what is still missing, say `FINISH` when the request is fully handled, and reply with the name only.
- The reply is either a **helper name** or the word `FINISH`.

### `executor.py`: the hands

```python
async def execute_action(action, state, client):
    result = await execute_tool(client, action)
    if hasattr(result, "content"):
        if result.content:
            return result.content[0].text
    return str(result)
```

The planner only **decides**; this job **does it**: buys the item from the shop, then opens the package (`result.content[0].text`). `hasattr` asks "does the package have a `content` part?"; if not, it is simply turned into text with `str`. `state` is passed along but unused, so later versions could use it.

### `loop.py`: the heart of the agent

```python
state = create_state(user_request)
while can_continue(state):
    action = planner(state, tools)
    if action == "FINISH":
        answer = format_answer(state)
        finish(state, answer)
        break
    observation = await execute_action(action, state, client)
    add_action(state, action)
    record_observation(state, action, observation)
    next_step(state)
return state
```

Read it like a recipe:
1. Start a fresh notebook.
2. **While** there are steps left and we are not finished:
3. Ask the planner for the next action.
4. If it says `FINISH`, write the final answer, mark the job done and stop (`break`).
5. Otherwise run the action, write down which action and what came back, add 1 to the step counter, and go round again.
6. Hand back the notebook.

(The comments in the file call the `while` line "the heart of our agent".)

### `runner.py`: where you start it

- `format_answer(state)`: a job that sends the request, actions and observations to the AI and asks for a natural reply that does not mention planning, state or tools.
- `main()`: connect to the shop, list the tools, ask you for a request (`input("\nUser:")`), run the loop with all the pieces passed in (`planner`, `execute_action`, `format_answer`, the tools and the connection), print `state["final_answer"]`, disconnect.
- Passing jobs *as inputs* to `run_agent_loop` is allowed in Python: the loop does not care *which* planner it gets, so each part can be swapped.

> Because `mcp_client.py` starts `server.py` by relative name, run `python runner.py` from inside the `agent/` folder.

## 6. Key concepts

| Concept | Meaning |
|---|---|
| **Agent loop / ReAct** | Reason, act, observe, repeat until done |
| **State / memory** | The single source of truth passed to every component |
| **Observation** | The result a tool returns, fed back to the planner |
| **Stop conditions** | `FINISH` from the planner, or `max_steps` reached |
| **Dependency injection** | Passing functions in rather than hard-coding them |

## 7. Run it

```bash
cd 09_agent_loop_state/agent
python3 test_state.py     # no LLM or server needed
python3 runner.py         # try: "generate a password and tell me the current time"
```

## 8. Interview Q&A

**Q: How does an agent differ from day 8's single-shot flow?**
It loops: after each tool result it re-plans, so it can chain several tools and decide when it is finished.

**Q: How do you stop infinite loops?**
`max_steps` in `can_continue()`, plus an explicit `FINISH` signal.

**Q: How does the planner avoid repeating a tool?**
The prompt includes the completed actions and observations, and a rule says "never repeat an action". This relies on the LLM obeying, so a stricter design would enforce it in code.

**Q: Why pass `planner` and `execute_action` into the loop?**
To make the loop independent of implementations. It is easy to test with fakes and to swap components.

**Q: Why a state dict?**
It is simple, transparent and serialisable (loggable and resumable).

## 9. Known issues (and how day 10 improves them)
- `planner.py` sends `"role": "User"` (capital U). The valid role is lowercase `user`, and some servers reject it. Day 10 fixed this.
- The planner has no explicit task list, so it must infer what is left from observations. **Day 10 adds task decomposition.**
- `state.py` has no tasks or results, and `loop.py` has no parsing for a richer decision format.
- The planner reply is not validated, so a typo'd tool name goes to MCP and errors.
- Tools take no arguments, which is the same limitation as day 8.

## 10. Cheat sheet
```
state = create_state
while can_continue: planner -> (FINISH? answer) -> execute -> add_action -> record_observation -> next_step
Day 8 = one shot.  Day 9 = loop + memory.  Day 10 = loop + memory + task plan.
```
