# Day 08: MCP (Model Context Protocol): Tools as a Separate Server

**Theme:** move the tools out of the app into an **MCP server**. The agent now *discovers* tools at runtime and calls them over the protocol.

## 1. Pitch

> "On day 8 I introduced MCP. The tools live in `server.py` (built with FastMCP). The agent connects with an MCP client, **discovers** the available tools, shows their names and descriptions to an LLM planner, runs the chosen tool remotely, and finally asks the LLM to phrase a natural answer. Tools are decoupled from the agent, so I can add or change them without touching the agent code."

## Explained Simply (for everyone, even kids)

**The idea:** until now the helpers lived inside our program. Now they live in a **separate shop** (the MCP server). Our program walks over, **asks "what can you do?"**, picks something, and asks the shop to do it.

**Why it is nice:** the shop can add new helpers any time, and our program finds out automatically. It is like a phone that can download new apps without changing the phone.

**Everyday picture:** a restaurant. You read the menu (discover tools), tell the waiter what you want (call a tool), and the kitchen (the server) cooks it.

```mermaid
flowchart TD
    A["🧑 You ask for something"] --> B["🔌 Program connects to the shop"]
    B --> C["📜 Shop shows its menu of helpers"]
    C --> D["🤖 AI picks the right item from the menu"]
    D --> E["🛎️ Shop runs that helper"]
    E --> F["🤖 AI explains the result nicely"]
    F --> G["🖥️ You read the answer"]
```

| Word | What it means |
|---|---|
| **MCP** | A common language so any AI program can talk to any tool shop |
| **Server** | The program that offers the helpers |
| **Client** | The program that asks for help |

## Architecture and Workflow

### Architecture

```
┌──────────────────────── AGENT PROCESS ────────────────────────┐        ┌───────── MCP SERVER ─────────┐
│                                                               │        │  server.py (FastMCP)         │
│  agent.py                                                     │        │  @mcp.tool current_time     │
│   ├─ planner()  ──► LLM  "which tool?"                        │        │  @mcp.tool roll_dice        │
│   └─ generate_response() ──► LLM  "say it nicely"             │        │  @mcp.tool generate_password│
│                                                               │        └──────────────▲──────────────┘
│  mcp_client.py   connect / discover_tool / execute_tool /     │   MCP protocol        │
│                  disconnect  ─────────────────────────────────┼───────(stdio)─────────┘
└───────────────────────────────────────────────────────────────┘   list_tools, call_tool
```

The agent no longer imports tool functions. It **discovers** them at run time from the server, so tools can change without touching the agent.

### Workflow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as agent.py
    participant C as mcp_client
    participant S as MCP server
    participant L as LLM
    A->>C: connect()
    C->>S: start server.py, open session
    A->>C: discover_tool()
    C->>S: list_tools
    S-->>A: names and descriptions
    U->>A: request
    A->>L: planner prompt with tool descriptions
    L-->>A: tool name
    A->>C: execute_tool(name)
    C->>S: call_tool
    S-->>A: tool result
    A->>L: generate_response(request, result)
    L-->>A: natural answer
    A-->>U: print answer
    A->>C: disconnect()
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Build it yourself (5 steps)

1. `pip install fastmcp`. In `server.py` create `mcp = FastMCP("Time Server")` and decorate functions with `@mcp.tool()`. **The docstring is the tool description the LLM reads.**
2. Finish the file with `if __name__ == "__main__": mcp.run()`.
3. Write `mcp_client.py` with four async helpers: `connect` (`Client("server.py")` plus `__aenter__`), `discover_tool` (`list_tools`), `execute_tool` (`call_tool`), `disconnect` (`__aexit__`).
4. Check it with `test_client.py` before adding any LLM.
5. In `agent.py`: build a tool-description string, ask the LLM for a tool name, call `execute_tool`, then ask the LLM to phrase the result.

## 2. Files

| File | Purpose |
|---|---|
| `server.py` | FastMCP server "Time Server" exposing 3 tools |
| `mcp_client.py` | Thin async wrapper: `connect`, `disconnect`, `discover_tool`, `execute_tool` |
| `agent.py` | **Main app**: connect, discover, plan, execute, respond, disconnect |
| `test_client.py` | Checks the MCP plumbing without any LLM |

## 3. The MCP server (`server.py`)

```python
mcp = FastMCP("Time Server")

@mcp.tool()
def current_time(): ...
```

| Tool | Returns |
|---|---|
| `current_time` | `YYYY-MM-DD HH:MM:SS` |
| `roll_dice` | Random 1–6 |
| `generate_password` | Random 12-char password (`secrets`) |

The **function name becomes the tool name** and the **docstring becomes the description** the LLM reads. `mcp.run()` serves over **stdio**.

## 4. The MCP client (`mcp_client.py`)

| Function | What it does |
|---|---|
| `connect()` | `Client("server.py")` plus `__aenter__()`. FastMCP launches the server as a subprocess |
| `disconnect(client)` | `__aexit__()` closes it |
| `discover_tool(client)` | `await client.list_tools()` returns the tool objects (name, description, schema) |
| `execute_tool(client, name, args=None)` | `await client.call_tool(name, args or {})` |

All are `async`, because the client talks to another process.

## 5. Agent flow (`agent.py`)

```
1. connect()                      -> MCP client
2. discover_tool()                -> [current_time, roll_dice, generate_password]
3. input("You: ")
4. planner(request, tools)        -> LLM sees tool names+descriptions, replies with ONE tool name
5. execute_tool(client, name)     -> result object
6. generate_response(request, result) -> LLM turns raw output into a natural answer
7. disconnect()
```
This is a **single-shot** agent: one request, one tool, one answer. There is no loop yet (day 9).

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. New words today: **`async` / `await`** (a job that has to *wait* for another program; `await` means "wait here for the reply") and a **class-less "client"**, which is simply a connection to the shop of helpers.

**Big idea:** on Day 7 the helpers lived inside our program. On Day 8 they live in a **separate program, the MCP server (a shop)**. Our agent walks in, **asks what is on the shelf**, picks an item and buys it.

### `server.py`: the shop

```python
mcp = FastMCP("Time Server")

@mcp.tool()
def current_time():
    """ returns the current date and time in a human-readable format """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
```

- `FastMCP("Time Server")` opens a shop with a name.
- `@mcp.tool()` is the **sticker** "put this job on the shelf for customers". The sentence in `""" """` is the **price tag description**: the AI reads it to decide whether the item fits the request, so it must be accurate.
- `current_time` returns the time as `year-month-day hours:minutes:seconds`.
- `roll_dice` returns a random number 1-6 (`random.randint(1, 6)`).
- `generate_password` builds a 12-symbol password: `''.join(secrets.choice(characters) for _ in range(12))` means "pick one random symbol 12 times and glue the picks together". `secrets` is the safe random picker.
- At the bottom, `if __name__ == "__main__":` means "only when this file is started directly", then `mcp.run()` opens the shop. You never start it yourself: the client launches it.

### `mcp_client.py`: the shopping assistant (four small jobs)

| Job | What it does in plain words |
|---|---|
| `connect()` | Starts `server.py` as a background program and opens a line to it (`Client("server.py")`). `__aenter__` is the formal "open the door", kept open for later calls. Returns the connection. |
| `discover_tool(client)` | Asks the shop "what do you sell?" (`list_tools()`) and returns the list; each item has a `.name` and `.description`. |
| `execute_tool(client, tool_name, args=None)` | Buys one item by name. `args` is an optional order form (extra details); if none is given, an empty one `{}` is sent. |
| `disconnect(client)` | Politely leaves and closes the shop (`__aexit__`). |

### `test_client.py`

A hand test **without the AI**: connect, list the tools, buy `current_time`, print the text (`result.content[0].text` opens the package the shop returns), disconnect. `asyncio.run(main())` is the starter motor for any `async` job.

### `agent.py`: the whole trip, one question

```python
def build_tool_descriptions(tools):
    tool_descriptions = ""
    for tool in tools:
        tool_descriptions += f"""
        Tool: {tool.name}
        Description: {tool.description}
        """
    return tool_descriptions
```
Turns the shop's list into **plain text** for the AI: for each item, its name and description. The menu is *discovered*, not typed by hand.

```python
def planner(user_request, tools):
    ...prompt: "You are an AI Planner. Available Tools: ... Select best tool. Reply only tool name."
    tool_name = response.choices[0].message.content.strip()
    return tool_name
```
The AI reads the menu and your request and answers with **one item name**.

```python
def generate_response(user_request, tool_result):
    ...prompt: "The user asked ... The tool returned ... Respond naturally, concisely, do not mention tools."
```
A second AI call turns the raw result into a friendly sentence.

```python
async def main():
    client = await connect()                       # 1 enter the shop
    tools = await discover_tool(client)            # 2 read the shelf
    user_request = input("\nYou: ")                # 3 you ask
    tool_name = planner(user_request, tools)       #   the AI chooses
    tool_result = await execute_tool(client, tool_name)   # 4 buy it
    final_answer = generate_response(user_request, tool_result)  # 5 friendly reply
    print(final_answer)
    await disconnect(client)                       # 6 leave

if __name__ == "__main__":
    asyncio.run(main())
```

- The six numbered lines match the six steps in the architecture diagram. Every line with `await` is a moment when the program waits for the shop.
- Inside `main`, the name `client` means the **shop connection**, even though outside it means the AI phone. The comment in the file points this out.
- It handles **one question, then ends**. Day 9 adds a loop.

## 6. Key concepts

| Concept | Meaning |
|---|---|
| **MCP** | An open protocol that standardises how LLM apps discover and call tools and data sources |
| **Server / client** | Server hosts tools. Client (inside the agent) lists and calls them |
| **Tool discovery** | The agent learns tools at runtime, so there is no hard-coded list in the planner prompt |
| **stdio transport** | Client and server talk through the subprocess's stdin and stdout |
| **FastMCP** | A Python library that makes MCP servers and clients a few lines of code |
| **async/await** | Needed because calls to the server are I/O-bound. Run with `asyncio.run(main())` |

## 7. Run it

```bash
cd 08_mcp_tools                   # Client("server.py") is a relative path, so run from here
python3 test_client.py     # no LLM needed: lists tools and calls current_time
python3 agent.py           # try: "roll a dice" or "what is the time?"
```

## 8. Interview Q&A

**Q: What problem does MCP solve?**
Without it, every app hard-codes its own tools and glue code. With MCP, any compliant client can use any compliant server, like USB for AI tools.

**Q: Why does the tool docstring matter?**
It is the description the planner LLM sees. A vague docstring leads to wrong tool choices.

**Q: What does `list_tools()` return?**
Tool objects with `name`, `description` and an input schema.

**Q: Why `async`?**
Tool calls cross a process boundary and take time. Async lets the program wait without blocking.

**Q: How is this better than day 7's local `tools.py`?**
Tools are discovered dynamically and can be reused by other apps or languages. The agent code doesn't change when tools are added.

## 9. Known issues
- `execute_tool` passes no arguments, so tools needing parameters aren't supported yet.
- The planner reply isn't validated against the tool list. Extra words from the LLM would cause a "tool not found" error.
- In `agent.py`, `main()` has a local `client` (MCP) that shadows the module-level `client` (OpenAI). It works, but naming them `llm` and `mcp` would be clearer.
- The `roll_dice` docstring mentions "given number of sides" but the function takes no parameter.
- Single tool call only. Multi-step requests ("password AND time") aren't handled.

## 10. Cheat sheet
```
server.py  = tools (FastMCP)          mcp_client.py = connect / list / call / disconnect
agent.py   = discover -> plan -> call -> explain
```
