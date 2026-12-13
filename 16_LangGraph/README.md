# Day 16: LangGraph (Agent as a Graph, Human Approval, MCP Tools)

**Theme:** the day 9 agent loop (plan, act, observe) is rebuilt as a **LangGraph graph**. Each step is a **node**, the arrows are **edges**, and a new **human approval** node pauses the agent before every tool call. Progress is saved by a **checkpointer** so the run can stop and resume.

## 1. Pitch

> "On day 16 I rebuilt my agent loop with LangGraph. The state is a TypedDict, and four nodes (planner, approval, tool, answer) are connected with conditional edges. Before any tool runs, an `interrupt()` pauses the graph and asks a human to approve. An in-memory checkpointer stores the paused state, so `main.py` resumes the graph with `Command(resume=...)`. Tools still come from an MCP server over stdio. A `max_steps` limit stops endless loops."

## Explained Simply (for everyone, even kids)

**The idea:** day 9 was a helper that decided what to do, did it, and repeated. Day 16 draws that helper as a **board game map**: each square is a job, and arrows tell it which square to go to next.

**New rule:** before the helper uses any tool, it must **stop and ask you**: "May I do this?". If you say **yes**, it does the job. If you say **no**, it skips the job and writes the final answer.

**Everyday picture:** a shop assistant who asks the manager "Can I open the safe?" before every single use, and waits for a yes.

```mermaid
flowchart TD
    A["🧑 You ask a question"] --> B["🧠 Planner picks the next helper tool"]
    B --> C{"Is everything done?"}
    C -- "yes (FINISH)" --> G["✍️ Answer writer"]
    C -- "no" --> D["✋ Stop and ask you: approve?"]
    D -- "you say yes" --> E["🔧 Tool does the job"]
    D -- "you say no" --> G
    E --> F{"Too many steps?"}
    F -- "no" --> B
    F -- "yes" --> G
    G --> H["🖥️ You read the final answer"]
```

| Word | What it means |
|---|---|
| **Graph** | A map of jobs (nodes) joined by arrows (edges) |
| **Node** | One job: planner, approval, tool or answer |
| **Edge / conditional edge** | The arrow to the next job; conditional means "pick the arrow by a rule" |
| **State** | The shared notebook every node reads and writes |
| **Interrupt** | Pause the graph and wait for a human |
| **Checkpointer** | Saves the notebook at each step so the run can be resumed |
| **MCP server** | The shop that provides the tools |

## Architecture and Workflow

### Complete architecture

```
                         YOU (terminal)
                              │  question, then "yes" / "no" when asked
                              ▼
┌───────────────────────────────────── main.py ──────────────────────────────────────┐
│ 1. connect() to the MCP server        4. graph.ainvoke(initial_state, config)       │
│ 2. discover_tools()                   5. while result has "__interrupt__":          │
│ 3. build_graph(tools, client)               ask the human, then                     │
│                                             graph.ainvoke(Command(resume=answer))   │
└───────┬───────────────────────────────────────────┬────────────────────────────────┘
        │ builds                                    │ runs
        ▼                                           ▼
┌─────────────────────────────── graph.py (LangGraph StateGraph) ────────────────────────────────┐
│                                                                                                 │
│  START ─► ┌─────────┐  tool name  ┌──────────┐  yes   ┌────────┐  continue                      │
│           │ planner │────────────►│ approval │───────►│  tool  │──────┐                         │
│           │  node   │             │  node    │        │  node  │      │                         │
│           └─▲───▲───┘             │interrupt │        └───┬────┘      │                         │
│             │   │ FINISH          └────┬─────┘            │ stop      │                         │
│             │   │                      │ no               │ (max_steps)                         │
│             │   │                      ▼                  ▼                                     │
│             │   └────────────────►┌──────────┐◄───────────┘                                    │
│             └─────────────────────┤  answer  │───► END                                          │
│               (loop back)         │  node    │                                                  │
│                                   └──────────┘                                                  │
│  Checkpointer: InMemorySaver (keeps the paused state, key = thread_id "demo-1")                 │
└───────┬────────────────────────────┬──────────────────────────────┬─────────────────────────────┘
        │ planner node               │ tool node                    │ answer node
        ▼                            ▼                              ▼
 agent/planner.py            agent/executor.py              agent/runner.py
 LLM picks ONE tool          execute_action() ──►           format_answer()
 name or FINISH              agent/mcp_client.py            LLM writes the reply
        │                    execute_tool()                         │
        ▼                            │ stdio                        ▼
   LLM server (Ollama)               ▼                        LLM server (Ollama)
                              agent/server.py (FastMCP)
                              current_time, roll_dice, generate_password

 Shared notebook: agent/state.py  AgentState { user_request, current_step, max_steps, actions,
                  observations, action, approval, finished, final_answer }
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant M as main.py
    participant G as LangGraph
    participant P as planner node
    participant A as approval node
    participant T as tool node
    participant S as MCP server
    participant W as answer node
    M->>S: connect and discover_tools
    U->>M: question
    M->>G: ainvoke(initial_state)
    G->>P: run planner
    P-->>G: action = tool name
    G->>A: run approval
    A-->>M: interrupt (graph pauses, state saved)
    M->>U: Approve? (yes/no)
    U-->>M: yes
    M->>G: ainvoke(Command(resume="yes"))
    A-->>G: approval = yes
    G->>T: run tool
    T->>S: call_tool
    S-->>T: result
    T-->>G: observation saved, current_step + 1
    G->>P: planner again (next tool or FINISH)
    P-->>G: FINISH
    G->>W: run answer
    W-->>G: final_answer
    G-->>M: final state
    M-->>U: print result
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on. With two tools the approval pause (steps 8 to 11) happens twice.

### How the routes are chosen

| After node | Condition | Goes to |
|---|---|---|
| `planner` | action is `FINISH` | `answer` |
| `planner` | any tool name | `approval` |
| `approval` | `state["approval"] == "yes"` | `tool` |
| `approval` | anything else | `answer` (tool is skipped) |
| `tool` | `current_step < max_steps` | `planner` |
| `tool` | `current_step >= max_steps` | `answer` |

### Recent changes

| Change | Why |
|---|---|
| `agent/executor.py` now imports `from agent.mcp_client import execute_tool` | The program runs from this folder, so the module is `agent.mcp_client`; plain `mcp_client` raised `ModuleNotFoundError` |
| `agent/runner.py`: old imports and old `main()` commented out; `format_answer()` kept | The old loop used broken imports; only `format_answer()` is still needed by the graph |
| New `approval` node in `graph.py` using `interrupt()` | Human-in-the-loop: ask before any tool runs |
| `InMemorySaver` checkpointer passed to `compile()` | `interrupt()` needs saved state so the graph can be resumed |
| `main.py` resume loop with `Command(resume=decision)` | Passes the human's answer back into the paused graph |
| `approval: str` added to `AgentState` in `agent/state.py` | LangGraph drops keys that are not in the state schema, which caused `KeyError: 'approval'` |

### Build it yourself (8 steps)

1. `agent/server.py`: a FastMCP server with `@mcp.tool()` functions (`current_time`, `roll_dice`, `generate_password`).
2. `agent/mcp_client.py`: `connect`, `disconnect`, `discover_tools`, `execute_tool`.
3. `agent/state.py`: `AgentState(TypedDict)` with every key a node will return, **including `approval`**.
4. `agent/planner.py`: one LLM call that returns a single tool name or `FINISH`.
5. `agent/executor.py` and `agent/runner.py` (`format_answer`): run the tool, and write the final reply.
6. `graph.py`: write the four nodes, the three routing functions, then `StateGraph(AgentState)`, `add_node`, `add_edge(START, "planner")`, `add_conditional_edges`, `add_edge("answer", END)` and `compile(checkpointer=InMemorySaver())`.
7. In the approval node call `interrupt({...})`; its return value is what you pass to `Command(resume=...)`.
8. `main.py`: invoke with a `thread_id` config; while the result contains `__interrupt__`, ask the user and resume.

```python
decision = interrupt({"message": "Approve this tool call?", "action": state["action"]})
return {"approval": decision}          # needs "approval" in AgentState!
```

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: connect, build graph, run, handle approval pauses |
| `graph.py` | Nodes, routing functions and `build_graph()` |
| `agent/state.py` | `AgentState` TypedDict (shared notebook) |
| `agent/planner.py` | Picks the next tool name or `FINISH` |
| `agent/executor.py` | `execute_action()` runs a tool through MCP and returns its text |
| `agent/mcp_client.py` | MCP connection helpers (stdio, `agent/server.py`) |
| `agent/server.py` | MCP tool server: `current_time`, `roll_dice`, `generate_password` |
| `agent/runner.py` | `format_answer()` used by the answer node (old loop code commented out) |
| `agent/loop.py`, `agent/test_state.py` | Old day 9 leftovers with broken imports; **not used** |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `{ }` with labels is a form, `async`/`await` marks a job that must wait for another program. New idea today: a job can be **written inside another job**, and a job can be **handed to another part of the program as an input**.

**Big idea:** on Day 9 the agent was a `while` loop. Now it is drawn as a **board-game map** with the library **LangGraph**:
- each **square** (a *node*) is one job: `planner`, `approval`, `tool`, `answer`;
- the **arrows** (*edges*) say which square comes next, and some arrows depend on an answer ("conditional");
- the map has a **save button** (a *checkpointer*) so the game can stop at a square and carry on later;
- and a new square, **approval**, makes the agent **stop and ask a human** before it uses any tool.

All code is in `main.py`, `graph.py` and the `agent/` folder.

### `agent/state.py`: the notebook's shape

```python
class AgentState(TypedDict):
    user_request: str
    current_step: int
    max_steps: int
    actions: list
    observations: list
    action: str
    approval: str
    finished: bool
    final_answer: str
```

A `TypedDict` is a **form with named boxes and the type of thing each box holds** (`str` = text, `int` = whole number, `list` = a row of items, `bool` = yes/no). LangGraph needs this so it knows what the notebook looks like. Two boxes are new compared with Day 9: `action` (the planner's latest choice) and `approval` (the human's answer, `yes` or `no`).

### `agent/server.py`, `agent/mcp_client.py`, `agent/executor.py`

- `server.py` is the shop of helpers from Day 13: `current_time`, `roll_dice`, `generate_password(length=12)`.
- `mcp_client.py` is the shopping assistant (`connect`, `disconnect`, `discover_tools`, `execute_tool`). It starts the shop with `Client("agent/server.py")`, so run the program from the `16_LangGraph` folder.
- `executor.py`: `execute_action(action, state, client)` buys the chosen item and returns the text inside the package (`result.content[0].text`).

### `agent/planner.py`

Shows the AI the request, finished actions, observations and the menu of helpers, with rules (one action, no repeats, say `FINISH` when satisfied, reply with the name only). It returns the tool name or `FINISH`.

### `agent/runner.py`: only the answer-writer is still used

`format_answer(state)` asks the AI for a natural reply from the actions and observations without mentioning planning or tools. The older Day 9 starter code in this file is **commented out** (every line starts with `#`) because the graph replaced it.

### `graph.py`: the map itself

**Nodes (the squares):**

| Node | What it does |
|---|---|
| `planner_node` | Asks the planner for the next action. Returns two things to write on the notebook: `"action"` and `"finished": action == "FINISH"` (`==` means "is equal to"). |
| `approval_node` | **Pauses the game.** `interrupt({"message": "Approve this tool call?", "action": ...})` stops the graph and hands the question out. When the human's answer comes back, it is saved in `approval`. |
| `tool_node` | Runs the chosen helper, then returns the **updated** lists: observations (old list + new note), actions (old list + this one) and `current_step + 1`. |
| `answer_node` | Writes the final reply with `format_answer`, prints it and sets `finished` to True. |

`create_planner_node(tools)` and `create_tool_node(client)` are **"job-makers"**: each defines an inner job and returns it, so the inner job can use `tools` or `client` without them being passed every time. A node never changes the notebook directly; it **returns the boxes it wants to change**, and LangGraph applies them.

**Signposts (the "which way?" jobs):**

| Job | Question and answers |
|---|---|
| `route_after_planner` | Action is `FINISH`? → `finish`, else → `approval` |
| `route_after_approval` | Human said `yes`? → `approved`, else → `rejected` |
| `route_after_tool` | Steps used up (`current_step >= max_steps`)? → `stop`, else → `continue` |

**`build_graph(tools, client)`** draws the map:

```python
builder = StateGraph(AgentState)
builder.add_node("planner", create_planner_node(tools))
builder.add_node("approval", approval_node)
builder.add_node("tool", create_tool_node(client))
builder.add_node("answer", answer_node)

builder.add_edge(START, "planner")
builder.add_conditional_edges("planner",  route_after_planner,  {"approval": "approval", "finish": "answer"})
builder.add_conditional_edges("approval", route_after_approval, {"approved": "tool", "rejected": "answer"})
builder.add_conditional_edges("tool",     route_after_tool,     {"continue": "planner", "stop": "answer"})
builder.add_edge("answer", END)

return builder.compile(checkpointer=InMemorySaver())
```

- `add_node` puts a square on the map. `add_edge` draws a plain arrow. `add_conditional_edges` draws a **fork**: ask the signpost job, then follow the arrow named by its answer.
- Read it as: START → planner → (finish → answer, or approval) → (yes → tool, no → answer) → tool → (more steps → planner again, or answer) → END.
- `InMemorySaver()` is the **save button**. It keeps the paused game in the computer's memory so it can resume. It is lost when the program closes.

### `main.py`: playing the game, with a human in the loop

1. `connect()` to the shop, list the helpers, `build_graph(tools, client)`.
2. Ask for your request and make the starting notebook (`initial_state`) with `max_steps` 5.
3. `config = {"configurable": {"thread_id": "demo-1"}}` names **this game** so the save button knows which one to resume.
4. `result = await graph.ainvoke(initial_state, config)` starts the game. It runs until it ends **or hits the approval square and pauses**.
5. The `while True:` loop checks for a pause: `result.get("__interrupt__")`. If there is none, `break` (finished). If there is, it prints the banner **HUMAN APPROVAL REQUIRED**, the message and the tool name, and asks `Approve? (yes/no)`.
6. `graph.ainvoke(Command(resume=decision), config)` **resumes** the saved game, passing your answer into the paused `interrupt(...)`. The loop then checks again, because the next tool may need approval too.
7. The final state is printed. `try: ... finally:` guarantees the shop connection is closed even if something fails.

### Leftover files from earlier days

- `agent/loop.py` and `agent/test_state.py` are old Day 9 files. They import from folders named `Day16.` and `Day09.` that are not in this project, so they **cannot run** and are not used by the graph. Only the graph in `graph.py` is the working loop.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **StateGraph** | LangGraph's builder: nodes plus edges over a typed state |
| **Partial state updates** | A node returns only the keys it changes; LangGraph merges them |
| **Conditional edges** | A routing function returns a label, and a map turns the label into the next node |
| **Human in the loop** | `interrupt()` pauses; `Command(resume=value)` continues with the human's answer |
| **Checkpointer** | Required for interrupts; stores state per `thread_id` |
| **Termination** | `FINISH` from the planner, a rejection, or `max_steps` |

## 4. Run it

```bash
cd 16_LangGraph          # must run from here: the server path is relative
python3 main.py          # try: "generate a password and tell me the current time"
```
Answer `yes` at each approval prompt. The local model is slow, so planning and the final answer can take a while.

## 5. Interview Q&A

**Q: Why LangGraph instead of a `while` loop?**
The flow becomes explicit and inspectable, and you get checkpoints, interrupts and resuming for free.

**Q: How does the pause work?**
`interrupt()` stops the node and the graph returns `__interrupt__`. The checkpointer holds the state. `Command(resume=...)` re-enters the node and `interrupt()` returns that value.

**Q: Why did `approval` raise a `KeyError`?**
The key was missing from `AgentState`, so LangGraph discarded it. Every returned key must be declared in the state schema.

**Q: What if the user says no?**
The graph routes to `answer`, which explains using the observations so far; no tool runs.

## 6. Known limitations
- Only exactly `yes` approves; `y` counts as a rejection.
- A rejection ends the run instead of asking the planner for another option.
- `InMemorySaver` loses everything when the program exits.
- The planner returns a bare tool name, so tools with arguments are not supported yet (see day 13).
- `Client("agent/server.py")` is a relative path with a FastMCP deprecation warning.
- `agent/loop.py` and `agent/test_state.py` are unused and would fail if run.

## 7. Cheat sheet
```
START -> planner -> (FINISH -> answer) | (tool -> approval -> yes -> tool -> planner ...) | (no -> answer)
tool -> max_steps reached -> answer -> END
interrupt() pauses, Command(resume=...) continues, checkpointer + thread_id make it possible
Day 9 = while loop.  Day 16 = the same agent as a graph with human approval.
```
