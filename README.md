# AI Agent Development: Learning Path

A day-by-day project that builds an AI agent from a first LLM call up to an agent with tools, planning and long-term memory. Each folder has its own README with an architecture diagram, a workflow diagram and build-it-yourself steps.

## The whole project in simple words (for everyone, even kids)

Think of building a **smart helper robot**, one skill at a time:

| Step | What the robot learns | Everyday picture |
|---|---|---|
| Days 1-2 | To chat, and to play a character | Talking to a friend who can wear costumes |
| Days 4-5 | To use little helpers and read files | A receptionist who checks the clock and reads pages |
| Day 6 | To find the right book in a library | A librarian who knows what every book is about |
| Day 7 | To choose its own helper | A manager who hands out jobs |
| Day 8 | To visit a shop of helpers | Ordering from a menu in a restaurant |
| Days 9-10 | To plan, do steps and tick off a to-do list | Following a recipe or shopping list |
| Day 11 | To remember you tomorrow | A friend who keeps notes about you |
| Day 12 | To search a huge book quickly and carefully | Finding the best 3 pages in a thick cookbook |
| Day 13 | To use many shops of helpers at once, with details | A phone book plus a request form |

```mermaid
flowchart LR
    A["💬 Chat"] --> B["🎭 Characters"] --> C["🛠️ Helpers"] --> D["📚 Find the right page"]
    D --> E["🤖 Choose its own helper"] --> F["🔌 Shop of helpers"] --> G["🔁 Do steps until done"]
    G --> H["📝 To-do list"] --> I["📖 Remembers you"] --> J["🔍 Searches big books"]
```

## How the days build on each other

```
 Day 1   LLM call + chat history            messages list = memory
   │
 Day 2   + system prompt (roles)            persona
   │
 Day 4   + tools (keyword router)           Python functions as "hands"
   │
 Day 5   + file summarize / ask             document inside the prompt
   │
 Day 6   + RAG with embeddings              retrieve the right document by meaning
   │
 Day 7   + LLM chooses the tool             plan with the LLM, act in code
   │
 Day 8   + MCP server                       tools live outside the agent, discovered at run time
   │
 Day 9   + agent loop and state             plan, act, observe, repeat
   │
 Day 10  + task decomposition               what to do, then how
   │
 Day 11  + long-term memory                 recall and save across runs (SQLite + embeddings)
   │
 Day 12  + advanced RAG                     chunks, vector DB, hybrid search, LLM reranking
   │
 Day 13  + advanced MCP                     many servers (stdio and HTTP), tool registry, JSON arguments
```

## Final architecture (day 11)

```mermaid
flowchart LR
    U["User"] --> R["runner.py"]
    R --> LP["loop.py agent loop"]
    LP <--> MEM[("memory.db SQLite plus embeddings")]
    LP --> TP["task_planner: request to tasks"]
    LP <--> ST["state.py"]
    LP --> PL["planner: next task and tool"]
    LP --> EX["executor"]
    EX --> MC["mcp_client"]
    MC <--> SV["MCP server: current_time, roll_dice, generate_password"]
    LP --> AN["answer: final reply"]
    LP --> ME["memory_extractor: durable facts"]
    PL -.-> LLM{{"LLM"}}
    TP -.-> LLM
    AN -.-> LLM
    ME -.-> LLM
```

## Folders

| Day | Folder | Concept |
|---|---|---|
| 1 | `1_first_llm_chat` | LLM API call, conversation history |
| 2 | `2_role_based_assistant` | System prompts |
| 4 | `4_tool_basics` | Tools and a keyword router |
| 5 | `5_file_summarizer_qa` | Documents in prompts, grounded Q&A |
| 6 | `6_rag_embeddings` | Embeddings, cosine similarity, RAG |
| 7 | `7_llm_tool_planner` | LLM-driven tool selection |
| 8 | `8_mcp_tools` | Model Context Protocol |
| 9 | `9_agent_loop_state` | Agent loop and state |
| 10 | `10_task_planning_agent` | Task decomposition |
| 11 | `11_Memory` | Long-term semantic memory |
| 12 | `12_Advanced_RAG` | Chunking, ChromaDB, hybrid search, reranking |
| 13 | `13_Advanced_MCP` | Multiple MCP servers, tool registry, tool arguments |

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install openai python-dotenv numpy fastmcp
# each folder needs a .env with BASE_URL, API_KEY, MODEL
# days 6 and 11 also need:  ollama pull nomic-embed-text
```
