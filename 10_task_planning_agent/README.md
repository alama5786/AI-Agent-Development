# Day 10: Task Planning (Decompose First, Then Execute)

**Theme:** before acting, the agent breaks the request into an ordered **task list**. The planner then works through the tasks one at a time, picking a tool for each.

## 1. Pitch

> "On day 10 I added a task planner. A separate LLM call decomposes the user's request into short tasks, which are stored in the state with a `pending` or `completed` status. Each loop iteration the planner picks one pending task and the best tool, replying in a strict `TASK:` / `TOOL:` format that the loop parses. A task is only marked complete if the tool did not return an error, so failures trigger a re-plan."

## Explained Simply (for everyone, even kids)

**The idea:** for a big job, first write a **to-do list**, then do the items one by one and tick them off.

**How:** one AI call turns your request into a short list ("1. make a password, 2. get the time"). Then, each round, the program picks one unticked item and the right helper. If a helper fails, the item stays unticked so the AI can try something else. When every item is ticked, it writes the final answer.

**Everyday picture:** a shopping list. You do not wander the shop; you cross items off until the list is empty.

```mermaid
flowchart TD
    A["🧑 You give a big job"] --> B["📝 AI writes a to-do list"]
    B --> C{"Items left on the list?"}
    C -- "yes" --> D["🤖 AI picks ONE item and the right helper"]
    D --> E["🛠️ Run the helper"]
    E --> F{"Did it work?"}
    F -- "yes" --> G["✅ Tick the item off"]
    F -- "no" --> H["⚠️ Leave it, think again"]
    G --> C
    H --> C
    C -- "no, all done" --> I["🤖 AI writes the final answer"]
    I --> J["🖥️ You read it"]
```

| Word | What it means |
|---|---|
| **Task** | One small item on the to-do list |
| **Pending / completed** | Not done yet / done |
| **Decompose** | Break a big job into small pieces |

## Architecture and Workflow

### Architecture

```
┌──────────────────────────────── AGENT PROCESS ────────────────────────────────┐   ┌─ MCP SERVER ─┐
│ runner.py ─► loop.run_agent_loop()                                             │   │ server.py    │
│                 │                                                              │   │ 3 tools      │
│   LEVEL 1       ├─► task_planner.decompose_task()  ─► LLM ─► ["task1","task2"] │   └──────▲───────┘
│   (what?)       │                                                              │          │
│                 ▼                                                              │          │
│            state.py  { tasks:[{task,status}], actions, observations, results } │          │
│                 ▲  ▲                                                           │          │
│   LEVEL 2       │  └── planner.planner() ─► LLM ─► "TASK: .. / TOOL: .." | FINISH         │
│   (how?)        │                                                              │          │
│                 └── executor.execute_action() ─► mcp_client ────────────────────┼──────────┘
│                                                                                │
│            answer.format_answer(state) ─► LLM ─► final reply                   │
└────────────────────────────────────────────────────────────────────────────────┘
```

Two levels of planning: **WHAT** needs doing (`task_planner`) and **HOW** to do the next piece (`planner`).

### Workflow

```mermaid
flowchart TD
    A["User request"] --> B["create_state"]
    B --> C["decompose_task: LLM returns a list of tasks"]
    C --> D["add_task for each, status pending"]
    D --> E{"can_continue?"}
    E -- no --> Z["finish with format_answer if not finished"]
    E -- yes --> F["planner: TASK and TOOL, or FINISH"]
    F --> G{"FINISH?"}
    G -- yes --> H["format_answer, finish"] --> Z
    G -- no --> I["parse_decision gives task and tool"]
    I --> J{"valid?"}
    J -- no --> K["add_result: Invalid Planner decision, next_step"] --> E
    J -- yes --> L["execute_action on MCP server"]
    L --> M["add_action, record_observation, add_result"]
    M --> N{"observation starts with error?"}
    N -- no --> O["complete_task"]
    N -- yes --> P["add_result: planner must reconsider"]
    O --> Q["next_step"] --> E
    P --> Q
```

### Example trace: "generate password and tell me the current time"

| Phase | What happens |
|---|---|
| Decompose | `["Generate a password", "Get the current time"]`, both `pending` |
| Step 1 | `TASK: Generate a password` / `TOOL: generate_password`, task becomes `completed` |
| Step 2 | `TASK: Get the current time` / `TOOL: current_time`, task becomes `completed` |
| Step 3 | all tasks completed, so the planner returns `FINISH` |

### Build it yourself (6 steps)

1. Start from day 9.
2. Extend `state.py` with `tasks`, `current_task`, `results` and the helpers `add_task`, `complete_task`, `add_result`, `get_pending_tasks`, `all_tasks_completed`.
3. Write `task_planner.decompose_task()`: prompt for "one task per line, no numbering, nothing else", then `splitlines()` and drop blanks.
4. Change `planner.py` to show the task list and demand `TASK: <task>` / `TOOL: <tool>`.
5. In `loop.py` add `parse_decision()` (look for lines starting with `TASK:` and `TOOL:`). Mark a task complete only when the observation is not an error.
6. Move `format_answer` into `answer.py` and include tasks and results in its prompt.

## 2. Files

| File | Purpose |
|---|---|
| `runner.py` | Entry point: connect, discover tools, read request, run loop |
| `loop.py` | Agent loop plus `parse_decision()` |
| `task_planner.py` | `decompose_task()`: request to list of tasks |
| `planner.py` | Picks the next task and tool, or `FINISH` |
| `executor.py` | Runs a tool through MCP |
| `state.py` | State dict and helpers (tasks, results added this day) |
| `answer.py` | `format_answer()`: writes the final reply |
| `mcp_client.py`, `server.py` | MCP plumbing and tools (same as day 8) |
| `test_state.py`, `test_task_planner.py` | Manual tests |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Files `server.py`, `mcp_client.py`, `executor.py` and `test_state.py` are the same as on Days 8-9 (the shop of helpers, the shopping assistant, the "hands" that buy an item, and a hand-test of the notebook). Everything is inside the `agent/` folder.

**Big idea:** Day 9 chose the next *helper*. Day 10 first writes a **to-do list** (what must be done), then picks **one task and the helper for it**, ticks it off, and repeats. Planning happens at two levels: **what** to do, then **how**.

### `task_planner.py`: write the to-do list

```python
def decompose_task(user_request):
    prompt = f"""You are an AI task planner
    Break user request into smaller tasks
    Rules: only necessary tasks, in execution order, short actions, one per line, no numbers, no explanations
    User Request: {user_request}"""
    ...
    result = response.choices[0].message.content.strip()
    tasks = []
    for task in result.splitlines():
        line = task.strip()
        if line:
            tasks.append(line)
    return tasks
```

- The AI is asked for **one task per line**. `splitlines()` cuts the reply into its lines, `strip()` removes stray spaces, `if line:` skips empty lines, and `tasks.append(line)` puts each real one in a list. The result is a list of short sentences such as "generate a password" and "get the current time".
- `test_task_planner.py` tries it on "generate password and tell me the current time" and prints the two tasks.

### `state.py`: the notebook, now with a to-do list

It has the same boxes as Day 9 plus three new ones:

| New box | Plain meaning |
|---|---|
| `tasks` | The to-do list. Each entry is `{"task": "...", "status": "pending"}` |
| `current_task` | The task being worked on right now |
| `results` | Plain notes and tool outputs the planner can read |

New jobs:
- `add_task` adds an entry with status `pending`.
- `complete_task` finds the entry with the same text and changes its status to `completed`.
- `add_result` stores a note in `results`.
- `get_pending_tasks` returns the tasks still pending. The strange-looking `[... for item in ... if ...]` is a **one-line filter**: "give me the task text of every item whose status is pending".
- `all_tasks_completed` answers True only if **every** task is completed (`all(...)`).

The earlier jobs (`add_action`, `record_observation`, `next_step`, `can_continue`, `finish`) work exactly as on Day 9.

### `planner.py`: choose the task *and* the helper

Like Day 9's planner, but the prompt now also shows the **task list** and **intermediate results**, and demands a strict two-line answer:

```
TASK: <task>
TOOL: <tool>
```

or the single word `FINISH`. Its rules: select **one pending** task, pick the best helper for it, do not pick completed tasks, use the results, **reconsider the plan if an action failed**, and do not explain. A strict format lets the code read the answer reliably.

### `loop.py`: the loop with a to-do list

```python
def parse_decision(decision):
    task = None
    tool = None
    for line in decision.splitlines():
        line = line.strip()
        if line.startswith("TASK:"):
            task = line[5:].strip()
        elif line.startswith("TOOL:"):
            tool = line[5:].strip()
    return task, tool
```

Reads the planner's two lines. `line[5:]` cuts off the first five letters (`TASK:`) and keeps the rest. If a line is missing, that value stays `None` ("nothing").

```python
state = create_state(user_request)
for task in decompose_task(user_request):
    add_task(state, task)

while can_continue(state):
    decision = planner(state, tools)
    if decision.strip() == "FINISH":
        finish(state, format_answer(state))
        break

    task, tool = parse_decision(decision)
    if not task or not tool:
        add_result(state, "Invalid Planner decision")
        next_step(state)
        continue

    state["current_task"] = task
    observation = await execute_action(tool, state, client)
    add_action(state, tool)
    record_observation(state, tool, observation)
    add_result(state, observation)

    if not str(observation).lower().startswith("error"):
        complete_task(state, task)
    else:
        add_result(state, "The previous action failed. The planner must reconsider")
    next_step(state)

if not state["finished"]:
    finish(state, format_answer(state))
return state
```

In order:
1. Make the notebook, write the to-do list into it and print it.
2. Each round: ask the planner. If it says `FINISH`, write the answer and stop.
3. If the planner's reply is **not in the TASK/TOOL format**, note it, **use up a step** and try again (`continue`).
4. Otherwise run the helper, then write down the action, the observation and the result.
5. **Tick the task** only if the result does not start with "error". If it failed, leave it unticked and add a note telling the planner to think again.
6. If the step limit is reached without `FINISH`, still write an answer from what was gathered.

### `answer.py` and `runner.py`

- `answer.py` holds `format_answer(state)`: gives the AI the request, tasks, actions, observations and results, and asks for a **short natural answer without mentioning the planner, tools or internal state**. On Day 9 this job lived in `runner.py`.
- `runner.py` is the starter: connect, list helpers, read your request, run the loop, print `final_answer`, disconnect. Start it from inside the `agent/` folder.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Task decomposition** | Split a complex goal into small ordered steps |
| **Hierarchical planning** | One planner decides what, another decides how |
| **Structured output** | A strict reply format (`TASK:` / `TOOL:`) that code can parse |
| **Task status** | `pending` to `completed`; gives the planner an explicit to-do list |
| **Failure handling** | Errors leave the task pending and add a hint so the planner re-plans |
| **`max_steps`** | Safety limit so the loop always ends |

## 4. Run it

```bash
cd 10_task_planning_agent/agent
python3 test_state.py
python3 test_task_planner.py     # needs the LLM in .env
python3 runner.py                # "generate password and tell me the current time"
```

## 5. Interview Q&A

**Q: Why decompose first instead of planning step by step?**
An explicit task list gives the planner a clear definition of "done", reduces repeated or skipped work and makes progress visible.

**Q: Why a strict `TASK:` / `TOOL:` format?**
Free text is hard to parse. A fixed format lets `parse_decision` extract the values reliably, and bad output is caught as an invalid decision.

**Q: What if a tool fails?**
The task stays `pending`, a note is added to `results`, and the next planner call sees it and can retry or choose another tool.

## 6. Known issues
- The tool name from the planner is not checked against the real tool list.
- Tools take no arguments (the password length is fixed at 12).
- If the model returns text other than `FINISH` or the format, the step is wasted.
- No memory across runs. **Day 11 adds long-term memory.**

## 7. Cheat sheet
```
decompose_task -> tasks[pending]
loop: planner(TASK,TOOL) -> execute -> record -> complete_task -> next_step
FINISH -> format_answer
Day 9 = loop + state.  Day 10 = + task list.  Day 11 = + long-term memory.
```
