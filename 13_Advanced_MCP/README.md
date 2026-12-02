# Day 13: Advanced MCP (Many Servers, Tool Registry, Tool Arguments)

**Theme:** the agent now talks to **several MCP servers at once** (one over stdio, one over HTTP). It builds a **tool registry** so any tool can be called by name, and the planner returns **JSON with arguments**, so tools like `get_weather(city="Delhi")` work.

## 1. Pitch

> "On day 13 I made the agent multi-server. A tool manager connects to every configured MCP server, discovers their tools and builds a registry that maps each tool name to the connection that owns it. The planner sees every tool's input schema and replies with JSON, `{tool, arguments}`, so the agent can call tools that need parameters. The time server runs over stdio and is launched automatically; the weather server runs over HTTP as its own process."

## Explained Simply (for everyone, even kids)

**The idea:** before, the agent visited one shop of helpers. Now it can use **many shops at the same time**: a time shop and a weather shop. It keeps a **phone book** that says "the weather helper lives in the weather shop".

**New skill:** helpers can now be given **details**. Instead of just "get the weather", the agent says "get the weather **for Delhi**".

**Everyday picture:** a phone book plus a request form. Look up who handles the job, fill in the form (city = Delhi), and send it to the right shop.

```mermaid
flowchart TD
    A["🧑 You ask: weather in Delhi and the time?"] --> B["📒 Phone book lists helpers from ALL shops"]
    B --> C["🤖 AI picks a helper and fills in the details"]
    C --> D["📞 Phone book finds the right shop"]
    D --> E["🛎️ That shop does the job"]
    E --> F["✍️ Result is written in the notebook"]
    F --> G{"Anything left to do?"}
    G -- "yes" --> C
    G -- "no" --> H["🤖 AI writes the final answer"]
    H --> I["🖥️ You read it"]
```

| Word | What it means |
|---|---|
| **MCP server** | A shop that offers helpers (tools) |
| **Tool registry** | The phone book: tool name to shop |
| **Arguments** | The details given to a helper, such as `city = Delhi` |
| **Input schema** | The form that says which details a helper needs |
| **stdio vs HTTP** | Two ways to reach a shop: start it ourselves, or call one that is already open |

## Architecture and Workflow

### Architecture

```
┌────────────────────────────────── AGENT PROCESS ──────────────────────────────────┐
│ runner.py  (entry: servers list, format_answer, main)                              │
│     │                                                                              │
│     ▼                                                                              │
│ loop.py  run_agent_loop()  ◄────────► state.py  {request, actions, observations…}  │
│     │ PLAN                  │ ACT                                                  │
│     ▼                       ▼                                                      │
│ planner.py            executor.py  execute_action(action)                          │
│ LLM -> JSON           │                                                            │
│ {tool, arguments}     ▼                                                            │
│                  mcp_manager.py   tool_registry                                    │
│                  create_tool_registry / run_tool / close_servers                    │
│                       │  { "get_weather": {client A, tool}, "current_time": {client B, tool} }
│                       ▼                                                            │
│                  mcp_client.py  connect / discover_tools / execute_tool / disconnect
└───────────────┬──────────────────────────────────────────┬─────────────────────────┘
                │ stdio (started automatically)             │ HTTP http://127.0.0.1:8000/mcp
                ▼                                           ▼ (must be started by you)
   ┌─────────────────────────────┐             ┌──────────────────────────┐
   │ time-mcp-server/server.py   │             │ weather-mcp-server/      │
   │ current_time, roll_dice,    │             │ server.py                │
   │ generate_password(length)   │             │ get_weather(city)        │
   └─────────────────────────────┘             └──────────────────────────┘
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant R as runner.py
    participant M as mcp_manager
    participant S1 as Time server (stdio)
    participant S2 as Weather server (HTTP)
    participant P as planner (LLM)
    participant E as executor
    R->>M: create_tool_registry(servers)
    M->>S1: connect and list_tools
    M->>S2: connect and list_tools
    M-->>R: registry of all tools
    U->>R: weather in Delhi and the time?
    loop until FINISH or max_steps
        R->>P: state and tool descriptions with schemas
        P-->>R: JSON tool and arguments
        R->>E: execute_action
        E->>M: run_tool(name, arguments)
        M->>S2: call_tool get_weather city Delhi
        S2-->>R: Sunny, 32C (saved as an observation)
    end
    P-->>R: FINISH
    R-->>U: final answer from format_answer
    R->>M: close_servers
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Example trace

| Step | Planner returns | Observation |
|---|---|---|
| 1 | `{"tool": "get_weather", "arguments": {"city": "Delhi"}}` | `Sunny, 32°C` |
| 2 | `{"tool": "current_time", "arguments": {}}` | `02-12-2026 16:46:51` |
| 3 | `{"tool": "FINISH", "arguments": {}}` | `format_answer` writes the reply |

### Build it yourself (7 steps)

1. Create `time-mcp-server/server.py` (stdio) and `weather-mcp-server/server.py` with `@mcp.tool()` functions. Type hints (`city: str`) become the **input schema**.
2. Make the weather server HTTP: `mcp.run(transport="http", host="127.0.0.1", port=8000)`.
3. `mcp_client.py`: `connect`, `disconnect`, `discover_tools`, `execute_tool(client, name, arguments)`.
4. `mcp_manager.py`: loop over servers, connect, list tools and store `registry[tool.name] = {"client", "tool"}`. Add `run_tool` that looks the name up and raises `ValueError` for unknown tools.
5. `planner.py`: show each tool with its `input_schema` and require JSON `{"tool", "arguments"}`; parse with `json.loads`.
6. `executor.py` calls `run_tool`; `loop.py` is the same loop as day 9 but checks `action["tool"] == "FINISH"`.
7. `runner.py` lists the servers, builds the registry, runs the loop, prints the answer, closes servers. Check the servers first with `registry_demo.py`.

## 2. Files

| File | Purpose |
|---|---|
| `runner.py` | Entry point: servers list, registry, loop, `format_answer` |
| `loop.py` | Agent loop (plan, act, observe) |
| `planner.py` | LLM planner that returns JSON `{tool, arguments}` |
| `executor.py` | Runs the chosen action through the registry |
| `mcp_manager.py` | Connects to many servers, builds the registry, `run_tool`, `close_servers` |
| `mcp_client.py` | Wrapper for one connection (connect, discover, execute, disconnect) |
| `state.py` | Agent state and helpers |
| `registry_demo.py` | Tests the registry with no LLM |
| `auth_example.py` | Token check example (`MCP_TOKEN`); not wired in yet |
| `time-mcp-server/server.py` | stdio server: `current_time`, `roll_dice`, `generate_password` |
| `weather-mcp-server/server.py` | HTTP server: `get_weather(city)` |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` |

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Tool registry** | Dict from tool name to the client that owns it, so callers do not care which server hosts a tool |
| **Multi-server MCP** | One agent, many independent tool providers |
| **Transports** | `stdio`: the client launches the server as a subprocess. `http`: the server runs on its own and the client uses a URL |
| **Input schema** | JSON description of a tool's parameters, generated from Python type hints |
| **Structured planner output** | JSON instead of a bare tool name, so arguments can be passed |
| **FINISH pseudo-tool** | The planner's way of saying the job is done |
| **Authentication** | A server can require a secret token (see `auth_example.py`) |

## 4. Run it

Because the weather server uses HTTP, use **two terminals**:

```bash
# Terminal 1: leave this running
cd 13_Advanced_MCP
python3 weather-mcp-server/server.py

# Terminal 2
cd 13_Advanced_MCP
python3 registry_demo.py      # optional check, no LLM (edit it to use the weather URL)
python3 runner.py             # try: "what is the weather in Delhi and the time?"
```

If you see `RuntimeError: Client failed to connect: All connection attempts failed`, the weather server is not running.

## 5. Interview Q&A

**Q: Why a tool registry?**
It decouples the agent from server locations. The planner only knows tool names; the registry routes each call to the right connection.

**Q: stdio versus HTTP transport?**
stdio launches a local subprocess and is simple to use. HTTP lets a server run independently, be shared by several clients and live on another machine.

**Q: How does the LLM know what arguments to send?**
The tool's input schema, generated from the function's type hints, is placed in the planner prompt, and the model replies with matching JSON.

**Q: What if the planner invents a tool?**
`run_tool` raises `ValueError("Unknown tool: ...")`. A more robust loop would catch it and tell the planner to retry.

**Q: What if two servers expose the same tool name?**
The later server overwrites the earlier entry in the registry. Namespacing (`weather.get_weather`) avoids this.

## 6. Known limitations
- `json.loads` fails if the model wraps its JSON in text or code fences.
- Unknown tools or tool errors crash the loop instead of being reported to the planner.
- The weather server must be started manually; `runner.py` only launches stdio servers.
- Passing a plain string to `Client()` is deprecated by FastMCP; use `pathlib.Path(...)` for scripts in a future update.
- `auth_example.py` is not connected to any server yet.

## 7. Cheat sheet
```
servers -> connect each -> list_tools -> registry[name] = {client, tool}
loop:  planner -> {"tool","arguments"} -> run_tool(registry) -> observation -> next step
FINISH -> format_answer
Day 8 = 1 server.  Day 9 = loop.  Day 13 = many servers + registry + arguments.
```
