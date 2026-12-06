# Day 17: CrewAI (A Crew of Agents, Hierarchical Manager, MCP Tool, Memory)

**Theme:** on day 14 we built a multi-agent team by hand. On day 17 we use a framework, **CrewAI**, that gives us the pieces ready-made: **Agents** (role, goal, backstory), **Tasks**, a **Crew** and a **hierarchical manager**. One agent uses an **MCP tool** (the time server from earlier days), and **memory** lets a second crew remember a fact from the first.

## 1. Pitch

> "On day 17 I used CrewAI to build a team of three agents: a Researcher, a Python Developer and a Code Reviewer. Each has a role, goal and backstory, and each task passes its output to the next through `context`. The crew runs with `Process.hierarchical`, so a manager LLM delegates and checks the work. The researcher can call an MCP server tool, wrapped as a CrewAI `@tool`, to get the current time. With `memory=True` and a local Ollama embedder, a second crew answers 'what is my name?' from what the first crew stored. Everything runs locally on Ollama."

## Explained Simply (for everyone, even kids)

**The idea:** a small **company with a boss**. You give the company a project. The boss reads it and gives each part to the right person:
- the **Researcher** finds facts (and can look at a **clock** to write down the time),
- the **Programmer** writes code from the facts,
- the **Reviewer** checks the code and lists problems.

**Memory:** at the start you say "Hi, I am Aziz". The company **writes this in a notebook**. Later a different small team is asked "who introduced himself?" and finds the answer in that notebook.

**Everyday picture:** a school group project with a team leader, plus a class diary that remembers who said what.

```mermaid
flowchart TD
    A["🧑 You run main.py"] --> B["👔 Boss (manager) reads the project"]
    B --> C["🔎 Researcher: facts about AI agents"]
    C --> D["🕐 Looks at the clock (MCP time tool)"]
    D --> C
    C --> E["📓 Diary remembers: my name is Aziz"]
    C --> F["💻 Programmer writes agent-loop code"]
    F --> G["🧐 Reviewer finds problems"]
    G --> H["🖥️ You read the review"]
    E --> I["🧠 Second small team is asked: who introduced himself?"]
    H --> I
    I --> J["📖 Reads the diary: Aziz Alam"]
```

| Word | What it means |
|---|---|
| **Agent** | An AI worker with a role, a goal and a backstory |
| **Task** | One job: description, expected output, and which agent does it |
| **Crew** | The team: agents plus tasks plus how they work together |
| **Process** | How the work is organised: `sequential` (in order) or `hierarchical` (a manager decides) |
| **Manager LLM** | The boss model used in hierarchical mode |
| **Context** | Passing one task's result into the next task |
| **Tool** | A function an agent may call (here, the MCP time tool) |
| **Memory** | Facts stored (as embeddings) and recalled in later tasks or crews |

## Architecture and Workflow

### Complete architecture

```
                                   YOU:  python3 main.py
                                             │
                                             ▼
┌─────────────────────────────────────── main.py ───────────────────────────────────────┐
│  DEMO 1: crew.kickoff()  ─► print FINAL RESULT                                         │
│  DEMO 2: memory_crew.kickoff() ─► print MEMORY RESULT                                  │
└──────────────┬────────────────────────────────────────────────────────┬────────────────┘
               ▼                                                        ▼
┌─────────────────────────── crew.py ───────────────────────────────────────────────────┐
│ crew        = Crew(agents=[researcher, coder, reviewer],                               │
│                    tasks=[research_task, coding_task, review_task],                    │
│                    process=hierarchical, manager_llm, memory=True, embedder=Ollama)    │
│ memory_crew = Crew(agents=[researcher], tasks=[memory_task], memory=True, same embedder)│
└───────┬───────────────────────────────┬──────────────────────────────┬────────────────┘
        ▼                               ▼                              ▼
  agents.py                         tasks.py                        llm.py
  researcher (+ MCP tool)           research_task  ──context──►     llm          = ollama/qqwen3:4b *
  coder                             coding_task    ──context──►     manager_llm  = ollama/qwen3:4b
  reviewer                          review_task
        │                           memory_task
        │ researcher uses
        ▼
  mcp_tools.py   @tool "MCP Current Time"  ──asyncio.run──►  mcp_client.py  connect / execute_tool / disconnect
                                                                   │ stdio (starts server.py itself)
                                                                   ▼
                                                           server.py  (FastMCP "Time Server")
                                                           current_time, roll_dice, generate_password

  LLM + embeddings:  Ollama at http://localhost:11434   (chat model qwen3:4b, embeddings nomic-embed-text)
  * see "Known limitations": the doubled "q" looks like a typo
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant M as main.py
    participant C as Crew (manager LLM)
    participant R as Researcher
    participant T as MCP time tool
    participant D as Coder
    participant V as Reviewer
    participant Mem as Memory (Ollama embeddings)
    participant Q as memory_crew
    U->>M: python3 main.py
    M->>C: crew.kickoff()
    C->>R: delegate research_task
    R->>T: MCP Current Time
    T-->>R: 05-12-2026 19:56:56
    R-->>C: explanation plus time
    C->>Mem: store result (includes the user's name)
    C->>D: delegate coding_task with research as context
    D-->>C: Python agent-loop code
    C->>V: delegate review_task with code as context
    V-->>C: problems and improvements
    C-->>M: final review
    M-->>U: FINAL RESULT
    M->>Q: memory_crew.kickoff()
    Q->>Mem: search for who introduced himself
    Mem-->>Q: Aziz Alam
    Q-->>M: the name
    M-->>U: MEMORY RESULT
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on. In hierarchical mode the manager may also send work back to an agent if it is not satisfied, so a real run can contain extra steps.

### How the data flows between tasks

| Task | Agent | Receives | Produces |
|---|---|---|---|
| `research_task` | Researcher | the text (includes "I am Aziz Alam") | explanation of agent loop, tools, state, observations, plus the MCP time |
| `coding_task` | Coder | research output (`context`) | simple Python agent-loop code |
| `review_task` | Reviewer | code (`context`) | review with problems and improvements |
| `memory_task` | Researcher (in `memory_crew`) | nothing, only memory | the name of the person |

### Build it yourself (8 steps)

1. Create a venv and install: `pip install crewai python-dotenv openai "fastmcp<4"` (CrewAI needs `mcp<2`, so FastMCP 4 does not work next to it).
2. Make sure Ollama runs and has both models: `ollama pull qwen3:4b` and `ollama pull nomic-embed-text`.
3. `server.py`: FastMCP server with `@mcp.tool()` functions.
4. `mcp_client.py`: `connect`, `disconnect`, `discover_tools`, `execute_tool` (as in earlier days).
5. `mcp_tools.py`: write an async function that connects, calls the tool and disconnects; wrap it with `@tool("MCP Current Time")` and `asyncio.run(...)`.
6. `llm.py`: `LLM(model="ollama/qwen3:4b")` for the workers and another for the manager.
7. `agents.py` and `tasks.py`: define the three `Agent`s (role, goal, backstory, llm, tools) and the `Task`s (`description`, `expected_output`, `agent`, `context=[previous_task]`).
8. `crew.py`: `Crew(agents, tasks, process=Process.hierarchical, manager_llm=..., memory=True, embedder={"provider": "ollama", ...})`; then `main.py` calls `crew.kickoff()`.

```python
crew = Crew(
    agents=[researcher, coder, reviewer],
    tasks=[research_task, coding_task, review_task],
    process=Process.hierarchical,     # a manager delegates the tasks
    manager_llm=manager_llm,
    memory=True,
    embedder={"provider": "ollama",
              "config": {"model_name": "nomic-embed-text",
                         "url": "http://localhost:11434/api/embeddings"}},
)
result = crew.kickoff()
```

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: runs the main crew, then the memory crew, printing both results |
| `crew.py` | Builds `crew` (3 agents, hierarchical, memory) and `memory_crew` (1 agent, memory) |
| `agents.py` | `researcher` (has the MCP time tool), `coder`, `reviewer` |
| `tasks.py` | `research_task`, `coding_task`, `review_task`, `memory_task` |
| `llm.py` | Ollama models for the workers (`llm`) and the manager (`manager_llm`) |
| `mcp_tools.py` | CrewAI `@tool` that wraps the MCP `current_time` call |
| `mcp_client.py` | MCP connection helpers (`Client("server.py")` over stdio) |
| `server.py` | MCP server: `current_time`, `roll_dice`, `generate_password` |

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Role, goal, backstory** | The three fields CrewAI turns into an agent's system prompt |
| **Hierarchical process** | A manager agent assigns tasks, reviews results and can ask for rework; needs `manager_llm` |
| **Task context** | Explicit hand-over of results from one task to another |
| **Tool wrapping** | MCP tools are not CrewAI tools, so a `@tool` function calls MCP on the agent's behalf |
| **Sync versus async** | CrewAI calls tools synchronously and the MCP client is async, hence `asyncio.run()` |
| **Memory with embeddings** | Text is stored as vectors and recalled by meaning; here via `nomic-embed-text` on Ollama |
| **Local-first** | `ollama/...` model names and an Ollama embedder: no cloud keys needed |

## 4. Run it

```bash
cd 17_CrewAI                                  # must run from here: "server.py" is a relative path
python3 -m venv .venv17 && source .venv17/bin/activate
pip install crewai python-dotenv openai "fastmcp<4"
ollama pull qwen3:4b && ollama pull nomic-embed-text
python3 main.py
```
With a small local model the run can take many minutes because the manager adds extra LLM calls. Watch the `verbose` output to see which agent is working.

## 5. Interview Q&A

**Q: What does CrewAI give you over writing the agents yourself (day 14)?**
Agent, task, crew, delegation, context passing, tool calling and memory are built in, so you describe the team instead of coding the loop.

**Q: Hierarchical versus sequential process?**
Sequential runs tasks in list order. Hierarchical adds a manager LLM that chooses who does each task and validates the result; it is more flexible but slower and costs more LLM calls.

**Q: How does an agent use an MCP tool in CrewAI?**
You wrap the MCP call in a function decorated with `@tool`. The agent's LLM sees the tool name and docstring and decides when to call it.

**Q: How does the second crew know the name?**
Both crews have `memory=True` and the same embedder. The first run stores what happened (including the introduction), and the second run searches that memory.

**Q: Why `context=[...]` on tasks?**
It passes the earlier task's output into the later one so the coder sees the research and the reviewer sees the code.

## 6. Known limitations
- `llm.py` has `"ollama/qqwen3:4b"` (double "q") for the worker model. This is probably a typo for `qwen3:4b`; without a model of that name the worker agents' calls fail. The manager model is spelled correctly.
- Memory recall depends on the embedder and storage working; if `nomic-embed-text` is not pulled, memory fails.
- `from crewai import Memory` in `crew.py` is unused (memory is enabled with `memory=True`).
- `mcp_current_time` opens and closes a new MCP connection (and server process) for every call.
- `Client("server.py")` is a relative path, so run the program from inside this folder.
- The memory demo only works if the first crew finished and stored its memory.
- A small model may skip the time tool or ignore the task wording.
- CrewAI needs `mcp<2`, which conflicts with FastMCP 4 in a shared environment; use a separate venv with `fastmcp<4`.
- There is no `.env` file; CrewAI uses the `ollama/` model names directly. Copy one from another folder only if a library asks for credentials.

## 7. Cheat sheet
```
Agent(role, goal, backstory, llm, tools)      Task(description, expected_output, agent, context)
Crew(agents, tasks, process=hierarchical, manager_llm, memory=True, embedder=ollama)
crew.kickoff() -> manager delegates: research (+ MCP time tool) -> code -> review
memory_crew.kickoff() -> answers "who introduced himself?" from stored memory
Day 14 = hand-built team.  Day 17 = the same idea with a framework.
```
