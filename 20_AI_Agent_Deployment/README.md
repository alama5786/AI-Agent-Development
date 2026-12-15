# Day 20: AI Agent Deployment (FastAPI, Docker, Health Checks, Rate Limiting, Evaluation)

**Theme:** the day 19 LangChain agent (MCP tools plus a knowledge-base search tool) is put **behind a web API** so other programs can talk to it, **packaged in a Docker container** so it runs the same everywhere, and given the safety features a real service needs: health and readiness checks, a rate limit, a timeout, retries and logging. A small **evaluation** script checks that the agent picks the right tool.

## 1. Pitch

> "On day 20 I deployed my agent as a service. A FastAPI app exposes `POST /chat`, which takes a message and returns the agent's answer, plus `GET /health` and `GET /ready` (the ready check asks Ollama whether it is reachable). Every request gets a unique id for the logs, a per-client rate limit (10 requests per 60 seconds, otherwise HTTP 429), a 30-second timeout (HTTP 504) and a retry with exponential back-off. The agent is the day 19 one: MCP tools from a FastMCP server plus a `search_knowledge` tool over a FAISS index of `notes.txt`. A Dockerfile and a `docker-compose.yml` at the repo root package everything, with the Ollama address passed in as an environment variable. Finally, an evaluation script asks fixed questions and checks the agent called the expected tool."

## Explained Simply (for everyone, even kids)

**The idea:** until now the helper robot lived on your own desk and only you could talk to it. Day 20 turns it into a **shop with a front counter**:
- The **front counter** (FastAPI) takes a question on a slip of paper and hands back the answer.
- A **"Open?" sign** (`/health`) says the shop is open, and a **"Kitchen ready?" check** (`/ready`) asks whether the brain (Ollama) is awake.
- A **doorman** (rate limit) lets one customer ask only 10 questions a minute, so nobody floods the shop.
- A **kitchen timer** (timeout) gives up after 30 seconds, and the cook **tries once more** if the first attempt fails (retry).
- Every customer slip gets a **ticket number** (request id) so the manager can find it in the diary (logs).
- The whole shop is packed into a **shipping container** (Docker) so it can be opened anywhere and works the same.
- A **test customer** (evaluation) asks three set questions and checks the right helper was used.

```mermaid
flowchart TD
    A["🧑 Client: POST /chat {message}"] --> B["🚪 FastAPI app (main.py)"]
    B --> C{"Rate limit OK? (10 per 60 s)"}
    C -- "no" --> D["429 Rate limit exceeded"]
    C -- "yes" --> E["⏱️ Run agent with 30 s timeout and retry"]
    E --> F["🤖 LangChain agent"]
    F --> G["🔌 MCP tools: time, dice, password"]
    F --> H["📓 search_knowledge: FAISS over notes.txt"]
    F --> I["🧠 Ollama model (qwen3:4b)"]
    E -- "too slow" --> J["504 Agent request timed out"]
    E -- "error" --> K["500 Agent execution failed"]
    E -- "ok" --> L["200 {answer}"]
```

| Word | What it means |
|---|---|
| **API** | A way for programs to talk to your program over the web |
| **FastAPI** | A Python tool for building an API |
| **Endpoint** | One address of the API, such as `/chat` |
| **Health check** | "Is the service running?" |
| **Readiness check** | "Can the service do real work right now?" (is Ollama reachable) |
| **Rate limit** | A cap on how many requests one client may send in a time window |
| **Timeout** | Give up if it takes too long |
| **Retry with back-off** | Try again after a growing pause |
| **Docker image / container** | A packed copy of the app and everything it needs / a running copy |
| **Evaluation** | An automatic check that the agent behaves as expected |

## Architecture and Workflow

### Complete architecture

```
 Client (curl, browser /docs, another program)
        │  POST /chat  {"message": "..."}
        ▼
┌──────────────────────────── main.py (FastAPI app "AI Agent API") ──────────────────────────┐
│ GET /health  -> {"status": "ok"}                                                           │
│ GET /ready   -> asks OLLAMA_BASE_URL/api/tags (2 s timeout) -> ready / not_ready           │
│ POST /chat:                                                                                │
│   1. request_id = uuid4()          client_id = request.client.host                         │
│   2. check_rate_limit(client_id)   sliding window: max 10 per 60 s  -> else 429            │
│   3. asyncio.wait_for(run_agent(message), timeout=30)   -> TimeoutError -> 504             │
│        run_agent = @retry(2 attempts, exponential wait 1-4 s)  agent.ainvoke(messages)     │
│   4. answer = result["messages"][-1].content   -> ChatResponse(answer)                     │
│   5. any other exception -> logged with traceback -> 500                                   │
└──────────────┬─────────────────────────────────────────────────────────────────────────────┘
               ▼ uses
┌── schemas.py ──────────┐  ┌── agent.py ───────────────────────────────────────────────────┐
│ ChatRequest{message}   │  │ create_agent_instance():                                      │
│ ChatResponse{answer}   │  │   mcp_tools = await client.get_tools()                        │
└────────────────────────┘  │   tools = mcp_tools + [search_knowledge]                      │
                            │   create_agent(model=model, tools=tools)                      │
┌── model.py ────────────┐  └──────┬───────────────────────────┬────────────────────────────┘
│ ChatOllama(MODEL_NAME, │         ▼                           ▼
│  base_url=OLLAMA_...)  │  ┌─ mcp_tools.py ───────┐   ┌─ rag_tool.py ──────────────────────┐
└────────────────────────┘  │ MultiServerMCPClient │   │ @tool search_knowledge(question)   │
                            │  stdio: python       │   │   retriever.invoke -> joined text  │
                            │  server.py           │   └──────────┬─────────────────────────┘
                            └──────────┬───────────┘              ▼
                                       ▼                 ┌─ retriever.py ───────────────────┐
                            ┌─ server.py (FastMCP) ─┐    │ notes.txt -> split(300/50) ->    │
                            │ current_time,         │    │ nomic-embed-text -> FAISS ->     │
                            │ roll_dice,            │    │ as_retriever()                   │
                            │ generate_password     │    └──────────────────────────────────┘
                            └───────────────────────┘

 evaluation/  test_cases.py (3 questions + expected tool)  evaluate.py (did the agent call it?)
              run_evaluation.py (loop over the cases, print PASS / FAIL)

 Repo root:   Dockerfile  +  docker-compose.yml   (package and run the app on port 8001)
```

### Workflow of one `/chat` request

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant A as FastAPI (main.py)
    participant R as Rate limiter
    participant G as Agent
    participant O as Ollama
    participant M as MCP server
    C->>A: POST /chat {"message": "Roll a dice"}
    A->>R: check_rate_limit(client ip)
    R-->>A: allowed
    A->>G: run_agent (timeout 30 s, retry x2)
    G->>O: messages + tool list
    O-->>G: tool call: roll_dice
    G->>M: call roll_dice
    M-->>G: 4
    G->>O: messages + tool result
    O-->>G: "You rolled a 4"
    G-->>A: result messages
    A-->>C: 200 {"answer": "You rolled a 4"}
```

> The numbers show the order. If the rate limiter says no, step 3 never happens and the client gets 429 at once. If steps 3-8 take more than 30 seconds, the client gets 504.

### The API at a glance

| Method and path | Purpose | Success | Failure |
|---|---|---|---|
| `GET /health` | Is the process alive? | `{"status": "ok"}` | none |
| `GET /ready` | Can Ollama be reached? | `{"status": "ready"}` | `{"status": "not_ready"}` (still HTTP 200) |
| `POST /chat` | Ask the agent | `{"answer": "..."}` | 429 rate limit, 504 timeout, 500 agent error |

Try it:

```bash
curl http://127.0.0.1:8001/health
curl -X POST http://127.0.0.1:8001/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "What is the current time?"}'
```

FastAPI also gives an interactive page at `http://127.0.0.1:8001/docs`.

### Build it yourself (8 steps)

1. `schemas.py`: two Pydantic classes, `ChatRequest` (one text field `message`) and `ChatResponse` (one field `answer`). FastAPI uses them to check the input and shape the output.
2. `model.py`: `ChatOllama` with the model name and Ollama address read from environment variables (defaults `qwen3:4b` and `http://localhost:11434`).
3. Copy from Day 19: `server.py` (FastMCP tools), `mcp_tools.py`, `retriever.py` and `notes.txt`, and put the retriever in a `@tool` called `search_knowledge` in `rag_tool.py`.
4. `agent.py`: a function that gets the MCP tools, adds `search_knowledge` and returns `create_agent(...)`.
5. `main.py`: the FastAPI app with `/health`, `/ready` and `/chat`, the rate limiter, timeout, retry and logging.
6. `evaluation/`: three test cases, a checker that looks for the expected tool call, and a runner.
7. Write the `Dockerfile` and `docker-compose.yml` at the repo root.
8. Run locally with `fastapi dev main.py --port 8001`, then in Docker.

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | The FastAPI app: endpoints, rate limit, timeout, retry, logging |
| `schemas.py` | Request and response shapes for `/chat` |
| `agent.py` | `create_agent_instance()`: builds the agent with MCP tools plus knowledge search |
| `model.py` | The `ChatOllama` model, configured from environment variables |
| `mcp_tools.py` | `MultiServerMCPClient` that starts `server.py` over stdio |
| `server.py` | FastMCP server with `current_time`, `roll_dice`, `generate_password` |
| `rag_tool.py` | `search_knowledge` tool wrapping the retriever |
| `retriever.py` | Builds the FAISS index from `notes.txt` |
| `notes.txt` | The knowledge base (MCP and LangChain facts) |
| `requirements.txt` | Python packages for the container |
| `.env` | Settings (Ollama address, model); not committed |
| `gitignore` | Meant to be `.gitignore`; see known limitations |
| `evaluation/test_cases.py` | The questions and the tool each should trigger |
| `evaluation/evaluate.py` | `check_tool`: was the expected tool called? |
| `evaluation/run_evaluation.py` | Runs every test case and prints PASS or FAIL |
| `../Dockerfile` | Image recipe (at the repo root) |
| `../docker-compose.yml` | One-command run with the `.env` file (at the repo root) |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `{ }` with labels is a form, `[ ]` is a list, `@something` is a sticker on the job below it, `async`/`await` marks a job that has to wait.

### `schemas.py`: the two slips of paper

```python
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    answer: str
```

A `class ... (BaseModel)` is a **form template**. `ChatRequest` has one box, `message`, that must hold text. `ChatResponse` has one box, `answer`. FastAPI uses them to **check** what comes in (a request without `message` is refused) and to **shape** what goes out.

### `model.py`: choosing the brain from settings

```python
load_dotenv()
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3:4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
model = ChatOllama(model=MODEL_NAME, base_url=OLLAMA_BASE_URL)
```

- `load_dotenv()` reads the private `.env` file into the computer's settings.
- `os.getenv("NAME", "default")` means "use the setting called NAME; if it is missing, use the default".
- So the same code works on your laptop (`localhost`) and in Docker (a different address) **without editing the code**. Only the settings change.

### `server.py`, `mcp_tools.py`, `retriever.py`, `notes.txt`

Unchanged from Day 19: the shop of helpers (time, dice, password), the address book that starts it, and the searchable notebook built from `notes.txt` (cut into 300-character pieces, turned into meaning-numbers with `nomic-embed-text`, filed in FAISS).

### `rag_tool.py`: the notebook as a helper

`search_knowledge(question)` is stuck with `@tool`, so the AI may call it. It searches the notebook and returns the found pieces joined together. (The file also imports a few unused things left over from Day 19.)

### `agent.py`: assembling the agent

```python
async def create_agent_instance():
    mcp_tools = await client.get_tools()
    tools = mcp_tools + [search_knowledge]
    return create_agent(model=model, tools=tools)
```

Visit the shop to learn its helpers (`await` = wait for the reply), add the notebook helper to the same list, and build an agent that has all of them. It is a **job that builds the agent when called**, not a ready-made agent sitting in a variable.

### `main.py`: the front counter

**1. Settings and logging**

```python
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("ai_agent")
```

Where Ollama lives (used by the readiness check) and a **diary** that stamps every line with the time and a level (INFO, WARNING, ERROR).

**2. The doorman: `check_rate_limit`**

```python
REQUEST_LIMIT = 10
WINDOW_SECONDS = 60
request_times = defaultdict(deque)

def check_rate_limit(client_id):
    now = time.time()
    times = request_times[client_id]
    while times and now - times[0] > WINDOW_SECONDS:
        times.popleft()
    if len(times) >= REQUEST_LIMIT:
        return False
    times.append(now)
    return True
```

- Each visitor (identified by their address, `client_id`) has a **queue of the times they asked** (`deque` is a line you can remove from the front of).
- On each request, remove the times older than 60 seconds from the front. If **10 or more** remain, answer `False` ("too many"). Otherwise add the current time and answer `True`.
- This is a **sliding window**: "no more than 10 in any 60-second stretch". The queues live in memory, so they reset when the app restarts and are not shared between several copies of the app.

**3. The retrying cook: `run_agent`**

```python
@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
async def run_agent(message):
    return await agent.ainvoke({"messages": [{"role": "user", "content": message}]})
```

- `@retry(...)` is a sticker from the `tenacity` library: if the job fails, **try again**, at most 2 attempts, waiting 1 to 4 seconds in between (the wait grows each time: *exponential back-off*).
- The job sends your message to the agent in the usual `messages` list and waits for the result (`ainvoke`).

**4. Start-up and shut-down: `lifespan`**

```python
@asynccontextmanager
async def lifespan(app):
    logger.info("application_starting")
    yield
    logger.info("application_shutting_down")
```

Code before `yield` runs **once when the app starts**; code after it runs **once when it stops**. Here both only write a line in the diary.

**5. The app and the two checks**

```python
app = FastAPI(title="AI Agent API", version="1.0.0", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

`@app.get("/health")` is the sticker meaning "when someone visits the address `/health`, run this job". It simply answers `ok`: "the process is alive".

```python
@app.get("/ready")
async def ready():
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2.0)
        if response.status_code == 200:
            return {"status": "ready"}
        return {"status": "not_ready"}
    except Exception:
        return {"status": "not_ready"}
```

Knocks on Ollama's door (`/api/tags` lists its models) with a 2-second patience. Code `200` means "OK" on the web, so the answer is `ready`. Any other code, or any failure (`except Exception`), gives `not_ready`.

**6. The main counter: `POST /chat`**

```python
@app.post("/chat", response_model=ChatResponse)
async def chat(request: Request, body: ChatRequest):
    request_id = str(uuid.uuid4())
    client_id = request.client.host
    if not check_rate_limit(client_id):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    ...
    try:
        result = await asyncio.wait_for(run_agent(body.message), timeout=30)
        answer = result["messages"][-1].content
        return ChatResponse(answer=answer)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Agent request timed out")
    except Exception:
        logger.exception("agent_failed request_id=%s", request_id)
        raise HTTPException(status_code=500, detail="Agent execution failed")
```

In order:
1. `body: ChatRequest` means FastAPI has already checked the incoming JSON against the form.
2. `uuid.uuid4()` makes a unique **ticket number** for this request; it appears in every log line so one request can be followed through the diary.
3. The doorman is asked; if the client is over the limit, `HTTPException(429)` ends the request with "Too Many Requests".
4. `asyncio.wait_for(..., timeout=30)` runs the agent but **gives up after 30 seconds**.
5. `result["messages"][-1].content` takes the **last message** in the conversation, which is the agent's final answer.
6. The `try / except` handles trouble: too slow gives **504** (Gateway Timeout); anything else is logged **with full details** (`logger.exception`) and the client gets a short **500** message, so internal details do not leak.
7. Request start, completion and duration (`time.perf_counter()` stopwatch) are logged too.

### `evaluation/`: checking the agent's choices

- `test_cases.py`: a list of three forms, each with a `question` and the `expected_tool` ("What is the current time?" → `current_time`; "Roll a dice." → `roll_dice`; "Generate a 16-character password." → `generate_password`).
- `evaluate.py`: `check_tool(result, expected_tool)` goes through every message in the agent's result. `getattr(message, "tool_calls", [])` means "if the message lists tool calls, give them; otherwise an empty list". If any call has the expected name, it returns `True`, otherwise `False`.
- `run_evaluation.py`: builds the agent once, loops over the test cases, asks each question, calls `check_tool` and prints the question, the expected tool and `PASS` or `FAIL` (`"PASS" if passed else "FAIL"` is a one-line choice). Run it as a module from this folder: `python -m evaluation.run_evaluation`.
- It only checks **which tool was chosen**, not whether the final wording is good. It is a simple, repeatable safety net you can rerun after changing the prompt or the model.

### `Dockerfile` (repo root): the packing recipe

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY 20_AI_Agent_Deployment/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY 20_AI_Agent_Deployment /app/20_AI_Agent_Deployment
WORKDIR /app/20_AI_Agent_Deployment
EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

Line by line:
1. `FROM python:3.11-slim`: start from a small ready-made box that already has Python 3.11.
2. `WORKDIR /app`: work inside a folder called `/app`.
3. Copy **only** `requirements.txt` first and install the packages. Docker remembers finished steps, so when only your code changes it **skips the slow install**.
4. Copy the whole project folder in, and move into it.
5. `EXPOSE 8001`: a note that the app listens on port 8001.
6. `CMD [...]`: the command that starts when the container runs: `uvicorn` (the web server) serves `app` from `main.py`, on `0.0.0.0` (reachable from outside the container) at port 8001.

Because the recipe copies paths such as `20_AI_Agent_Deployment/...`, it is built **from the repo root**.

### `docker-compose.yml` (repo root): one command to run it

```yaml
services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8001:8001"
    env_file:
      - ./20_AI_Agent_Deployment/.env
```

Compose is a **checklist for running containers**: build the image from this Dockerfile (`context: .` is the repo root), connect port 8001 on your computer to port 8001 in the container, and load the settings from the `.env` file. After that, `docker compose up --build` replaces a long `docker run` command.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Service, not a script** | The agent is reachable by any program through HTTP |
| **Request validation** | Pydantic models reject malformed input before any agent code runs |
| **Liveness vs readiness** | `/health` = process is up; `/ready` = its dependency (Ollama) answers |
| **Rate limiting** | A sliding window per client address protects a slow, costly model |
| **Timeout** | `asyncio.wait_for` makes sure no request hangs for ever (504) |
| **Retry with back-off** | A short repeat with growing pauses survives brief glitches |
| **Request id** | A unique id in every log line makes one request traceable |
| **Config from environment** | Same code, different settings per machine (`OLLAMA_BASE_URL`) |
| **Container** | The app and its libraries packed together; runs the same everywhere |
| **Layer caching** | Copy `requirements.txt` first so the install step is reused |
| **`host.docker.internal`** | The name a container uses to reach services on your own computer, such as Ollama |
| **Tool-selection evaluation** | A fixed set of questions with the expected tool; PASS/FAIL |

## 4. Run it

**Locally (no Docker):**

```bash
source .venv/bin/activate                  # from the repo root
cd 20_AI_Agent_Deployment
ollama pull qwen3:4b
ollama pull nomic-embed-text
fastapi dev main.py --port 8001            # port 8000 may be used by the Day 13 weather server
```

**With Docker (from the repo root):**

```bash
cd /Users/azizalam/AI/AI-Agent-Development
docker build -t ai-agent-api .
docker run -p 8001:8001 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ai-agent-api
# or:  docker compose up --build
```

Inside a container, `localhost` means the container itself, so Ollama on your computer must be reached as `host.docker.internal`. The `.env` file in this folder already sets `OLLAMA_BASE_URL` that way, so it is meant for Docker, not for running locally.

**Evaluation:**

```bash
cd 20_AI_Agent_Deployment
python -m evaluation.run_evaluation
```

## 5. Interview Q&A

**Q: What is the difference between `/health` and `/ready`?**
`/health` says the process is alive. `/ready` also checks a dependency (Ollama). An orchestrator uses health to restart a dead container and readiness to decide whether to send traffic to it.

**Q: Why a rate limit, and how does yours work?**
A model call is slow and costly, so one client must not flood the service. Each client address has a queue of request times; times older than 60 seconds are dropped, and with 10 left the request gets HTTP 429.

**Q: What are the limits of that rate limiter?**
It lives in the app's memory, so it resets on restart and is not shared if you run several copies. A real deployment would use something shared such as Redis, and it may need the real client address from a proxy header.

**Q: Why both a timeout and a retry?**
The timeout stops one request from hanging for ever. The retry recovers from a brief failure. Together they can make a failing request take longer than the timeout, so the timeout wraps the whole retrying call.

**Q: Why copy `requirements.txt` before the rest of the code in the Dockerfile?**
Docker caches each step. If only the code changes, the slow `pip install` layer is reused.

**Q: Why does the container use `host.docker.internal`?**
`localhost` inside the container is the container itself. That special name points to the host computer where Ollama runs.

**Q: How do you know the agent still works after a change?**
The evaluation script asks fixed questions and checks the expected tool was called. It is a regression check for tool selection.

**Q: What would you add before real production use?**
Authentication, a shared rate limiter, secrets handling, a model server in its own container, structured metrics, and a CI pipeline that runs the evaluation.

## 6. Known limitations (found while documenting)

- **`main.py` is out of step with `agent.py`.** `main.py` does `from agent import agent`, but `agent.py` now only defines `create_agent_instance()`, so starting the API fails with an import error. The app should create the agent once at start-up (for example inside `lifespan`) and keep it for `run_agent` to use.
- **`requirements.txt` is incomplete.** It lacks `tenacity` (imported by `main.py`) and the packages the agent needs: `langchain-community`, `langchain-text-splitters`, `langchain-mcp-adapters`, `faiss-cpu` and `fastmcp`. A Docker build succeeds, but the container would crash on start-up.
- `retriever.py` builds the index **when it is imported**, so start-up needs Ollama and `nomic-embed-text` available, and `notes.txt` is read by a relative path.
- `mcp_tools.py` starts the MCP server with `"command": "python"`; in a container that must be the image's Python (it is, in `python:3.11-slim`).
- `.env` sets `MODEL=qwen3:4b`, but `model.py` reads `MODEL_NAME`, so the value is ignored and the default is used.
- The file `gitignore` has no leading dot, so Git does not use it. It should be `.gitignore`, and a `.dockerignore` would keep `.env` and `__pycache__` out of the image.
- The rate limiter is in memory and per process; behind a proxy every client may look like the same address.
- `/ready` returns HTTP 200 even when it says `not_ready`; many platforms expect 503 for "not ready".
- The container runs as root and has no `HEALTHCHECK` line.
- `evaluation/run_evaluation.py` imports `from agent import ...`, so it must be run from this folder as a module (`python -m evaluation.run_evaluation`), and it needs a working Ollama.

## 7. Cheat sheet

```
POST /chat {"message": "..."}  ->  rate limit (10/60 s) -> wait_for(30 s) -> retry x2 -> agent.ainvoke
                               ->  200 {"answer"}  |  429  |  504  |  500
GET  /health  = alive          GET /ready = Ollama reachable
docker build -t ai-agent-api .                       (from the repo root)
docker run -p 8001:8001 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ai-agent-api
python -m evaluation.run_evaluation                  (tool selection PASS / FAIL)
Day 19 = agent built from LangChain parts.  Day 20 = that agent as a deployable service.
```
