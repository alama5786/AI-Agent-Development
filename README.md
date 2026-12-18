# AI Agent Development: Learning Path

A day-by-day project that builds an AI agent from a first LLM call up to an agent with tools, planning and long-term memory. Each folder has its own README with an architecture diagram, a workflow diagram and build-it-yourself steps.

## The whole project in simple words (for everyone, even kids)

Think of building a **smart helper robot**, one skill at a time:

| Step | What the robot learns | Everyday picture |
|---|---|---|
| Days 1-2 | To chat, and to play a character | Talking to a friend who can wear costumes |
| Day 3 | To follow good instructions | Five staff members with five job descriptions: same building, different behaviour |
| Days 4-5 | To use little helpers and read files | A receptionist who checks the clock and reads pages |
| Day 6 | To find the right book in a library | A librarian who knows what every book is about |
| Day 7 | To choose its own helper | A manager who hands out jobs |
| Day 8 | To visit a shop of helpers | Ordering from a menu in a restaurant |
| Days 9-10 | To plan, do steps and tick off a to-do list | Following a recipe or shopping list |
| Day 11 | To remember you tomorrow | A friend who keeps notes about you |
| Day 12 | To search a huge book quickly and carefully | Finding the best 3 pages in a thick cookbook |
| Day 13 | To use many shops of helpers at once, with details | A phone book plus a request form |
| Day 14 | To work as a team with a boss | A small company: researcher, coder, reviewer |
| Day 15 | To be reliable and safe | The same team in a well-run office with rules |
| Day 16 | To follow a map and ask permission | A board game where a grown-up approves risky moves |
| Day 17 | To use a ready-made team kit | A company with a boss, built from a kit |
| Day 18 | To prove every fact in a report | A student with note cards ticked by a teacher |
| Day 19 | To build from ready-made parts | A box of Lego parts snapped together |
| Day 20 | To open for customers, safely | A shop with a front counter, a doorman, a timer and a shipping container |
| Day 21 | To work in front of the customer, with a window | A research office with a glass wall: you watch each step, then get the report |

```mermaid
flowchart LR
    A["💬 Chat"] --> B["🎭 Characters"] --> B2["✍️ Good instructions"] --> C["🛠️ Helpers"] --> D["📚 Find the right page"]
    D --> E["🤖 Choose its own helper"] --> F["🔌 Shop of helpers"] --> G["🔁 Do steps until done"]
    G --> H["📝 To-do list"] --> I["📖 Remembers you"] --> J["🔍 Searches big books"]
    J --> K["👥 Team of agents"] --> L["🏢 Production-ready"] --> M["🗺️ Graph and approval"]
    M --> N["🧰 Crew kit"] --> O["🔬 Research agent"] --> P["🧱 LangChain parts"]
    P --> Q["🚢 Deployed API"]
    Q --> R["🖥️ Research web app"]
```

## How the days build on each other

```
 Day 1   LLM call + chat history            messages list = memory
   │
 Day 2   + system prompt (roles)            persona
   │
 Day 3   + prompt engineering               five role prompts with style and behaviour rules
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
   │
 Day 14  + multi-agent                      manager, research, coding and reviewer agents
   │
 Day 15  + production architecture          config, logging, retries, validation, permissions
   │
 Day 16  + LangGraph                        agent as a graph, human approval, checkpointer
   │
 Day 17  + CrewAI                           agents, tasks, hierarchical crew, memory
   │
 Day 18  + research agent                   plan, search, read, note, verify, report
   │
 Day 19  + LangChain                        model, prompt, tools, FAISS retriever, MCP adapters, create_agent
   │
 Day 20  + deployment                       FastAPI, health checks, rate limit, timeout, Docker, evaluation
   │
 Day 21  + research platform                web page, live progress (SSE), verified notes, Markdown report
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

## Reading the code with no Python knowledge

| You will see | Plain meaning |
|---|---|
| `import X` / `from X import Y` | Bring in a ready-made tool box (or one tool from it) written by someone else |
| `name = something` | Put `something` in a labelled box called `name` |
| `name(...)` | Do the job called `name`, using what is in the brackets |
| `def name():` | Teach the computer a new job called `name`; the indented lines are its steps |
| `@something` | A sticker on the job below it that changes how it is treated (for example, "the AI may use this") |
| `return` | Hand back the answer of a job |
| `[ ... ]` and `{ ... }` | A list of items, and a set of labelled items |
| `for x in items:` | Do the indented steps once for each item |
| `await` | Wait here until the reply arrives |
| `if __name__ == "__main__":` | Only do this when the file is started directly |

Every folder's README has a section that explains each of its code files in plain words ("Code explained in plain words"; in `19_LangChain` it is called "The code explained line by line").

## Folders

| Day | Folder | Concept |
|---|---|---|
| 1 | `01_first_llm_chat` | LLM API call, conversation history |
| 2 | `02_role_based_assistant` | System prompts |
| 3 | `03_Prompt_Engineering` | Prompt engineering: five assistants (teacher, Python expert, travel guide, coach, interviewer) |
| 4 | `04_tool_basics` | Tools and a keyword router |
| 5 | `05_file_summarizer_qa` | Documents in prompts, grounded Q&A |
| 6 | `06_rag_embeddings` | Embeddings, cosine similarity, RAG |
| 7 | `07_llm_tool_planner` | LLM-driven tool selection |
| 8 | `08_mcp_tools` | Model Context Protocol |
| 9 | `09_agent_loop_state` | Agent loop and state |
| 10 | `10_task_planning_agent` | Task decomposition |
| 11 | `11_Memory` | Long-term semantic memory |
| 12 | `12_Advanced_RAG` | Chunking, ChromaDB, hybrid search, reranking |
| 13 | `13_Advanced_MCP` | Multiple MCP servers, tool registry, tool arguments |
| 14 | `14_MultiAgent` | Manager with research, coding and reviewer agents |
| 15 | `15_ProductionReadyArchitecture` | Config, logging, retries, validation, permissions |
| 16 | `16_LangGraph` | Graph agent, human approval, checkpointer |
| 17 | `17_CrewAI` | Crew of agents, hierarchical manager, MCP tool, memory |
| 18 | `18_AI_research_agent` | Plan, search, verify and report with evidence |
| 19 | `19_LangChain` | LangChain components, FAISS RAG, MCP adapters, `create_agent` |
| 20 | `20_AI_Agent_Deployment` | FastAPI service, health and readiness, rate limiting, Docker, tool-selection evaluation |
| 21 | `21_AI_Research_Agent_Platform` | Web app: topic box, live progress stream, search, read, verify, Markdown report |

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install openai python-dotenv numpy fastmcp
# days 14-19 also use: ollama, langgraph, crewai, langchain, langchain-ollama,
#   langchain-community, langchain-mcp-adapters, faiss-cpu (see each folder's README)
# each folder needs a .env with BASE_URL, API_KEY, MODEL
# days 6, 11, 17, 19 and 20 also need:  ollama pull nomic-embed-text
```

Day 21 needs `fastapi[standard]`, `ollama`, `requests` and `beautifulsoup4`. Run it from `21_AI_Research_Agent_Platform` with `uvicorn main:app --reload --port 8001` (port 8000 is often taken by the Day 13 server), then open `http://127.0.0.1:8001`.

Day 20 also needs `fastapi[standard]`, `tenacity` and `httpx`. Run it with `fastapi dev main.py --port 8001` from `20_AI_Agent_Deployment`, or build the container from the repo root (the `Dockerfile` and `docker-compose.yml` live there):

```bash
docker build -t ai-agent-api .
docker run -p 8001:8001 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ai-agent-api
```
