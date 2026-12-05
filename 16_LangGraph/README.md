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
