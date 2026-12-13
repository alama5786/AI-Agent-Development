# Day 15: Production-Ready Architecture (Config, Logging, Retries, Validation, Permissions)

**Theme:** take the day 14 multi-agent system and make it **robust and maintainable**. The agents and the workflow are the same, but the code is reorganised into packages with central settings, one safe LLM gateway (timeouts and retries), logging, input validation and a tool-permission model.

## 1. Pitch

> "On day 15 I refactored the multi-agent system for production. All settings live in `config.py` and are read from `.env`. Every model call goes through a single `call_llm()` function that adds a timeout, retries with back-off and logging, instead of each agent creating its own client. User input is validated before any expensive call, progress is logged with timestamps, and a permissions module defines which agent may use which tool. The code is split into `agent/` (manager and state) and `workers/` (research, coding, reviewer)."

## Explained Simply (for everyone, even kids)

**The idea:** day 14 was a team that worked. Day 15 is the same team in a **well-run office** with proper rules:
- **One rule book** (`config.py`): all the settings are written in one place.
- **One phone line** (`llm.py`): everyone uses the same phone to call the AI, and if the line is busy it **redoes the call** a few times.
- **A diary** (`logger.py`): every important thing is written down with the time.
- **A front desk** (`validation.py`): it rejects empty or silly requests before work starts.
- **Key cards** (`permissions.py`): each person can only open the doors they need.

**Everyday picture:** a small company where the receptionist checks your request, the staff share one phone, everything is logged, and each worker only has the keys for their own rooms.

```mermaid
flowchart TD
    A["🧑 You give a task"] --> B["🛎️ Front desk checks it: not empty, not too long"]
    B -- "bad" --> X["❌ Polite error message"]
    B -- "good" --> C["👔 Boss starts and writes in the diary"]
    C --> D{"Who works next?"}
    D --> E["🔎 Researcher"]
    D --> F["💻 Programmer"]
    D --> G["🧐 Checker"]
    E --> H["📞 Shared phone: calls the AI, retries if busy"]
    F --> H
    G --> H
    H --> C
    D -- "approved or too many tries" --> I["✅ Finish"]
    I --> J["🖥️ You see notes, code, verdict"]
```

| Word | What it means |
|---|---|
| **Config** | Settings kept in one place instead of scattered in the code |
| **Retry** | Trying again when something temporarily fails |
| **Timeout** | The longest we wait for an answer |
| **Logging** | A time-stamped diary of what the program did |
| **Validation** | Checking input before using it |
| **Permission** | A rule about who is allowed to do what |

## Architecture and Workflow

### Architecture

```
                                  ┌──────────── .env ────────────┐
                                  │ MODEL BASE_URL API_KEY        │
                                  │ MAX_REVISIONS MAX_RETRIES     │
                                  │ TIMEOUT                       │
                                  └──────────────┬───────────────┘
                                                 ▼ read once
                                         ┌──────────────┐
                                         │  config.py   │  (defaults if a value is missing)
                                         └──────┬───────┘
              ┌──────────────────────────────────┼───────────────────────────┐
              ▼                                  ▼                           ▼
 ┌────────────────────────┐        ┌──────────────────────────┐   ┌─────────────────────┐
 │ main.py                │        │ llm.py  call_llm()       │   │ logger.py           │
 │ input -> run_manager   │        │ one client, timeout,     │   │ timestamped logs    │
 │ -> print results       │        │ retry with back-off      │   │ used by all modules │
 └───────────┬────────────┘        └──────────────▲───────────┘   └─────────────────────┘
             ▼                                    │ every model call
 ┌───────────────────────────── agent/manager.py ─┴─────────────────────────────┐
 │ run_manager(): validate_task ─► loop { choose_worker(state) ─► run worker }    │
 │        │ uses validation.py                       │                            │
 │        └─ agent/state.py  shared state dict       │                            │
 └──────────────────────────────────────────────────┼────────────────────────────┘
                                                    ▼
                 workers/research_agent.py   workers/coding_agent.py   workers/reviewer_agent.py

 permissions.py : TOOL_PERMISSIONS allow-list + is_tool_allowed()  (demonstrated at the end of main.py)
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant Mn as main.py
    participant Mg as manager
    participant V as validation
    participant W as workers
    participant L as llm.call_llm
    participant AI as LLM server
    U->>Mn: task
    Mn->>Mg: run_manager(task)
    Mg->>V: validate_task(task)
    V-->>Mg: cleaned task or ValueError
    loop until finish or revision limit
        Mg->>L: choose_worker prompt
        L->>AI: request with timeout
        AI-->>L: reply (retried on failure)
        L-->>Mg: worker name
        Mg->>W: research, write_code or review
        W->>L: worker prompt
        L->>AI: request
        AI-->>W: reply
        W-->>Mg: result saved in state
    end
    Mg-->>Mn: final state
    Mn-->>U: research, code, review, permission demo
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### What changed from day 14

| Concern | Day 14 | Day 15 |
|---|---|---|
| Settings | `os.getenv` in every file, `MAX_REVISIONS = 3` in code | One `config.py` with defaults, values in `.env` |
| LLM client | Each agent builds its own `OpenAI` client | One shared client in `llm.py` |
| Failures | Any error crashes the run | Timeout and up to 3 attempts with 2 s, 4 s waits |
| Visibility | `print` only | Timestamped logs for every call and decision |
| Input | Anything accepted | Empty and over-5000-character tasks are rejected |
| Tool access | Not considered | Allow-list per agent |
| Layout | Flat folder | `agent/` and `workers/` packages |

### Build it yourself (8 steps)

1. Start from the day 14 code and move the workers into `workers/` and the manager and state into `agent/`.
2. `config.py`: `load_dotenv()`, then constants such as `MODEL = os.getenv("MODEL", "qwen3:4b")`; convert numbers with `int()`.
3. `logger.py`: `logging.basicConfig(level=INFO, format=...)` and `logger = logging.getLogger("agent")`.
4. `llm.py`: create one `OpenAI(..., timeout=TIMEOUT)` client and write `call_llm(messages)` with a `for attempt in range(1, MAX_RETRIES + 1)` loop, a `try/except`, `time.sleep(attempt * 2)` between tries and a final `RuntimeError`.
5. Replace every `client.chat.completions.create(...)` in the agents with `call_llm(messages=[...])`.
6. `validation.py`: `validate_task()` raises `ValueError` for empty or too-long input; call it first in `run_manager()`.
7. `permissions.py`: a dict of agent name to a set of allowed tools and `is_tool_allowed(agent, tool)`.
8. In `main.py`, catch `ValueError`, print the results and call `demonstrate_permissions()`.

```python
for attempt in range(1, MAX_RETRIES + 1):
    try:
        return client.chat.completions.create(model=MODEL, messages=messages)....content
    except Exception as e:
        logger.error(e)
        if attempt == MAX_RETRIES: raise RuntimeError("LLM request failed")
        time.sleep(attempt * 2)
```

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: reads the task, runs the manager, prints results |
| `config.py` | Settings from `.env` with defaults |
| `llm.py` | `call_llm()`: the single gateway to the model (timeout, retries, logging) |
| `logger.py` | Shared logger with a timestamped format |
| `validation.py` | `validate_task()` input checks |
| `permissions.py` | Tool allow-list and a demo of allowed or denied checks |
| `agent/manager.py` | Manager agent: `choose_worker()` and `run_manager()` |
| `agent/state.py` | `create_state()`: the shared state dict |
| `workers/research_agent.py` | Research notes |
| `workers/coding_agent.py` | Writes or revises code |
| `workers/reviewer_agent.py` | Reviews code and returns JSON |
| `.env` | `MODEL`, `BASE_URL`, `API_KEY`, `MAX_REVISIONS`, `MAX_RETRIES`, `TIMEOUT` |

## 3. Settings reference

| Setting | Default | Meaning |
|---|---|---|
| `MODEL` | `qwen3:4b` | Chat model |
| `BASE_URL` | `http://localhost:11434/v1` | OpenAI-compatible server |
| `API_KEY` | `ollama` | Server key (dummy for Ollama) |
| `MAX_REVISIONS` | `8` | Maximum Coding Agent runs |
| `MAX_RETRIES` | `3` | Attempts per LLM call |
| `TIMEOUT` | `60` | Seconds to wait for the model (this folder's `.env` sets 300 because local models are slow) |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `{ }` with labels is a form, `try / except` means "try this; if it goes wrong, do that instead of crashing".

**Big idea:** the team from Day 14 works, but it is a **prototype**. Day 15 runs the same team like a **well-run office**: one rule book for settings, one phone line to the AI that redials when it fails, a diary with timestamps, a guard at the door that checks requests, and a list of who may use which tool. The *workflow* is the same; the *quality* is higher.

The code is now split into folders: `agent/` (manager and whiteboard), `workers/` (research, coding, reviewer) and a few helper files at the top.

### `config.py`: the rule book

```python
MODEL = os.getenv("MODEL", "qwen3:4b")
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", "8"))
```

- `os.getenv("NAME", "default")` means "read the setting called NAME from the private `.env` file; if it is missing, use the default". All settings are in one file instead of scattered numbers.
- `int(...)` is needed because settings arrive as **text**; `"8"` is turned into the number 8.

| Setting | Meaning | Default |
|---|---|---|
| `MODEL` | Which AI answers | `qwen3:4b` |
| `BASE_URL` | Where the AI server lives | local Ollama |
| `API_KEY` | Password for that server (Ollama ignores it) | `ollama` |
| `MAX_REVISIONS` | Most times the Coder may run | 8 |
| `MAX_RETRIES` | AI call attempts before giving up | 3 |
| `TIMEOUT` | Seconds to wait for the AI | 60 |

### `logger.py`: the office diary

```python
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("agent")
```

Set up **once**: every line written by the logger starts with the **time**, a **level** (INFO = news, WARNING = caution, ERROR = problem) and the message, e.g. `2026-12-05 08:49:08 | INFO | message`. Other files just write `from logger import logger` and then `logger.info("...")`. Unlike `print`, it records *when* things happened.

### `llm.py`: the one phone line to the AI

```python
client = OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=TIMEOUT)

def call_llm(messages):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(model=MODEL, messages=messages)
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            if attempt == MAX_RETRIES:
                raise RuntimeError("LLM request failed after ...")
            time.sleep(attempt * 2)
```

- **Every** AI call in the project goes through this one job, instead of each file making its own phone.
- `for attempt in range(1, MAX_RETRIES + 1)` tries up to 3 times (1, 2, 3).
- `try:` makes the call and, on success, immediately `return`s the reply text.
- `except Exception as e:` catches any failure, logs it, and, if this was the last attempt, stops with a clear `RuntimeError`.
- Otherwise it **waits** `attempt * 2` seconds (2 s, then 4 s) with `time.sleep` and tries again. A short pause often fixes a temporary glitch.
- `timeout=TIMEOUT` stops the program from waiting forever.

### `validation.py`: the guard at the door

```python
def validate_task(task):
    if not task:
        raise ValueError("Task cannot be empty.")
    task = task.strip()
    if len(task) > 5000:
        raise ValueError("Task is too long.")
    return task
```

Checks your request **before any slow AI call**. `if not task:` catches an empty text; `strip()` trims spaces; `len(task) > 5000` refuses an enormous request. A refused request raises `ValueError`, a polite stop signal that `main.py` shows as a message, not a crash. (Note: a request made only of spaces passes the first check and ends up empty after `strip()`.)

### `permissions.py`: who may use which tool

```python
TOOL_PERMISSIONS = {
    "research": {"get_weather", "read_file"},
    "coding":   {"read_file"},
    ...
}

def is_tool_allowed(agent_name, tool_name):
    allowed_tools = TOOL_PERMISSIONS.get(agent_name, set())
    return tool_name in allowed_tools
```

A **guest list** per worker (a `{ }` of names is a *set*, a bag with no repeats). `is_tool_allowed` answers True only if the tool is on that worker's list; an unknown agent gets an empty list, so it is denied everything ("deny by default"). `demonstrate_permissions()` prints a small `ALLOWED / DENIED` table for four examples; `{agent_name:10}` pads names so the columns line up. This is a **demonstration** only; the workers do not use tools yet.

### `agent/state.py`

The same whiteboard as Day 14: `task`, `research`, `code`, `review`, `history`, `revision_count`.

### `workers/research_agent.py`, `workers/coding_agent.py`, `workers/reviewer_agent.py`

The same three job descriptions as Day 14 (Researcher, Coder, Reviewer who answers in JSON). The only change: instead of building their own phone to the AI, they all call `call_llm(messages=[...])`. In `research_agent.py` the old private phone is left as `#` comment lines. The reviewer still turns the reply into a form with `json.loads`.

### `agent/manager.py`: the boss, now with safeguards

The same loop as Day 14, with these upgrades:
- `from config import MAX_REVISIONS`: the limit comes from the rule book, not a fixed number.
- `run_manager` starts with `task = validate_task(task)` (guard at the door).
- Every important moment is written with `logger.info(...)` (starting, each worker chosen, finishing) and `logger.warning(...)` when the limit is hit.
- **A bug fix:** the revision limit now applies **even when no review exists yet** (`if state["revision_count"] >= MAX_REVISIONS`). On Day 14 a manager that kept answering "coding" could loop forever because the review is cleared after every coding run.
- `choose_worker` calls `call_llm(...)` and returns `response.strip().lower()`.

### `main.py`: where you start it

Asks for a task, runs `run_manager(task)` inside `try: ... except ValueError as e:`. If the guard refused the request, it prints `Validation error: ...` and `return`s (stops). Otherwise it prints RESEARCH, CODE and REVIEW, then runs the permissions demonstration.

## 4. Key concepts

| Concept | Meaning |
|---|---|
| **Separation of concerns** | Each file has one job: config, logging, LLM access, validation, workflow |
| **Single gateway** | All model traffic passes one function, so reliability features exist in one place |
| **Retry with back-off** | Wait longer after each failure so a struggling server can recover |
| **Fail fast on bad input** | Validate before spending slow, costly model calls |
| **Observability** | Timestamped logs show what ran and how long it took |
| **Least privilege** | Each agent gets only the tools it needs; unknown agents get none |
| **Twelve-factor config** | Settings come from the environment, not from code |

## 5. Run it

```bash
cd 15_ProductionReadyArchitecture
python3 main.py        # try: "write a function that returns the second largest unique number"
```
The first line of every log entry is a timestamp, so you can see how long each LLM call took. On a small local model a full run can take many minutes. If you see `Request timed out`, increase `TIMEOUT` in `.env`.

## 6. Interview Q&A

**Q: Why a single `call_llm()` function?**
Reliability, logging and settings live in one place. Changing the provider, timeout or retry policy is a one-file change.

**Q: Why retry with back-off?**
Many failures are temporary (rate limits, overloaded server). Waiting a little longer after each failure gives it time to recover without hammering it.

**Q: Why validate input in code and not in the prompt?**
Code checks are cheap, deterministic and cannot be talked around. A prompt-based check costs a model call and can be ignored.

**Q: What does `permissions.py` give us?**
A deny-by-default allow-list so that if an agent is compromised or misbehaves it can only use the tools listed for it.

**Q: What would you add next?**
Tests with a fake `call_llm`, a total step limit, real enforcement of permissions when tools are called, and structured (JSON) logs.

## 7. Known limitations
- `permissions.py` is a demonstration: nothing calls `is_tool_allowed()` before a tool runs, and these agents do not use tools yet.
- `MAX_REVISIONS` defaults to 8, which is very slow with a local model. A value of 3 is more practical.
- The manager is still an LLM making a one-word routing decision, which is slow and can return an unexpected word (`ValueError: Unknown worker`).
- `review()` uses `json.loads`, so a reply wrapped in text or code fences raises an error.
- The OpenAI library retries silently on its own, so one failed attempt can last longer than `TIMEOUT`.
- A thinking model such as `qwen3:4b` generates long hidden reasoning, even for one-word answers.
- Only a validation `ValueError` is caught in `main.py`; other errors (for example `RuntimeError` after all retries) end the program with a traceback.

## 8. Cheat sheet
```
.env -> config.py -> llm.call_llm (timeout + retries + logs) -> used by manager and workers
main -> run_manager -> validate_task -> loop { choose_worker -> research | coding | review | finish }
logger.info(...) everywhere;  permissions = allow-list per agent
Day 14 = team of agents.  Day 15 = same team, production hygiene.
```
