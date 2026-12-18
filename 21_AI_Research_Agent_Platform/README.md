# Day 21: AI Research Agent Platform

## 1. Pitch

Day 18 built a research agent that ran in the terminal. Day 20 put an agent behind an API. Day 21 combines the two into a small **web product**. You open a page, type a topic, and watch the agent work live: searching, reading, taking notes, checking them. When it finishes, the page shows a Markdown report.

It runs fully on your machine. The model is `qwen3:4b` through Ollama, and web search uses DuckDuckGo with no API key.

## Explained Simply (for everyone, even kids)

Picture a **research office with a glass wall**.

- You hand a question to the front desk (the web page).
- Inside, a helper robot looks things up, reads pages and writes facts on note cards.
- A second check asks, "Does the evidence really back up this card?" Cards that pass get a tick.
- Because the wall is glass, you can see each step as it happens: "searching", "reading", "note saved".
- When enough ticked cards are collected, the robot writes a tidy report and slides it across the desk.

| Piece of the office | In the project |
|---|---|
| The front desk and window | `frontend/` (the web page) and `main.py` |
| The robot's brain and routine | `agent.py` |
| The robot's hands (search, read, note, check) | `tools.py` |
| The shape of messages passed around | `schemas.py` |

## Architecture and Workflow

### Complete architecture

```mermaid
flowchart LR
    U["👤 Browser page<br/>frontend/index.html + app.js"] -->|"GET /research?topic=..."| M["🚪 main.py<br/>FastAPI"]
    M -->|"live events (SSE)"| U
    M --> A["🤖 agent.py<br/>research_agent loop"]
    A -->|"chat + tools"| O["🧠 Ollama<br/>qwen3:4b"]
    A --> T["🛠️ tools.py"]
    T --> S["🔎 DuckDuckGo search"]
    T --> W["🌐 Web pages"]
    T --> N["📝 Notes (in memory)"]
    T -->|"verify_finding"| O
    A -->|"verified notes"| R["📄 generate_report"]
    R --> O
```

### Workflow of one research run

```mermaid
sequenceDiagram
    participant B as Browser
    participant M as main.py
    participant A as agent.py
    participant T as tools.py
    B->>M: GET /research?topic=...
    M->>A: run research_agent in a background thread
    loop up to 15 steps
        A->>A: enough verified notes? (2) then stop
        A->>T: search_web, read_webpage, add_research_note
        T-->>A: results
        A->>T: verify_finding (model checks the evidence)
        A-->>M: progress event
        M-->>B: data: {...} (live)
    end
    A->>A: generate_report from verified notes
    M-->>B: data: {"type":"complete","report":"..."}
    B->>B: show the report
```

### The API at a glance

| Method and path | What it does |
|---|---|
| `GET /` | Serves the web page |
| `GET /static/...` | Serves the page's CSS and JavaScript |
| `GET /health` | Returns `{"status": "healthy"}` |
| `POST /chat` | Runs the agent and returns the whole report in one reply (no live updates) |
| `GET /research?topic=...` | Runs the agent and streams progress events, then the report (used by the page) |

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | FastAPI app. Routes, CORS, static files, and the live event stream |
| `agent.py` | The research loop, the report writer, and the entry point `run_agent` |
| `tools.py` | Search, read page, note store, and evidence check |
| `schemas.py` | Shapes of the request, response and stream events |
| `frontend/index.html` | The page layout |
| `frontend/app.js` | Sends the topic, reads live events, draws the report |
| `frontend/style.css` | The dark visual theme |

## Code explained in plain words (no Python knowledge needed)

### `schemas.py`: the forms

A "schema" is a form with labelled boxes that must be filled in the right way.

- **`ChatRequest`**: one box, `message`, which must not be empty.
- **`ChatResponse`**: one box, `response`, holding the final report.
- **`StreamEvent`**: a form for progress messages (type, message, tool, step, plan, report). It describes the events but the code does not actually use it yet. Events are plain dictionaries.

### `tools.py`: the robot's hands

At the top there is a list called `_RESEARCH_NOTES`. It is the **note-card box**. It lives in memory only, so it is emptied when the server stops.

- **`clear_research_notes`**: empties the box before a new topic.
- **`search_web`**: asks DuckDuckGo's plain-HTML page for results, then picks out each result's title, link and short snippet. DuckDuckGo wraps links in its own redirect, so the code unwraps the real address from the `uddg` part. If the internet request fails, it returns an error message instead of crashing.
- **`read_webpage`**: downloads one page, deletes the parts that are not content (scripts, styles, menus, header, footer), and returns the plain text, cut to 12,000 characters.
- **`add_research_note`**: writes a card with `source`, `finding`, `evidence`, and `verified = False`.
- **`get_research_notes`**: returns copies of all cards.
- **`verify_finding`**: asks the model, "Does this evidence support this finding? Answer in JSON with `supported` and `explanation`." If the answer is yes, it calls `mark_note_verified`. If the model's reply cannot be understood, the code **assumes yes** (see limitations).
- **`mark_note_verified`**: finds the matching card (by similar text) and ticks it.
- **`get_verified_research_notes`**: returns only the ticked cards.

### `agent.py`: the robot's routine

- **`MODEL` and `TARGET_VERIFIED_NOTES`**: the model name, and the number of ticked cards needed (2).
- **`AVAILABLE_TOOLS` / `TOOLS`**: the menu of hands the model may use. The model picks a name, and the code looks up the real function.
- **`generate_report`**: gives the model the topic and the ticked cards, and asks for a clean Markdown report.
- **`research_agent`**: the main loop, with up to `max_steps` rounds. Each round:
  1. **Empty box first**: it clears old notes at the start.
  2. **Check if done**: with 2 verified notes it writes the report. After step 6 it settles for 1.
  3. **Ask the model** what to do next, giving it the tools.
  4. **If it answers with plain text** instead of a tool, the code ticks the latest note, or nudges it: "Please invoke a tool."
  5. **If it asks for tools**, the code runs each one, sends progress events, and shortens long page text to 1,200 characters so the model is not overloaded.
  6. **After each note is saved**, it is verified automatically.
  7. **After the last round**, it writes a report if any ticked notes exist, otherwise it reports an error.
- **`run_agent`**: a one-line wrapper used by `POST /chat`.

The `progress_callback` is a "walkie-talkie": whenever something happens, the agent calls it and the web layer passes the news on to the browser.

### `main.py`: the front desk

- **`lifespan`**: prints a message when the server starts and stops.
- **`app = FastAPI(...)`**: creates the web server.
- **CORS middleware**: lets pages from any address call the API (`"*"`).
- **`app.mount("/static", ...)`**: serves the `frontend` folder's files.
- **`GET /`**: returns `frontend/index.html`.
- **`GET /health`**: a quick "I'm alive".
- **`POST /chat`**: rejects an empty message (400), runs the agent in a worker thread so the server stays responsive, and returns the report (500 on a crash).
- **`GET /research`**: the live one.
  1. It makes a **queue**, which works like a mailbox.
  2. The agent runs in a separate thread and drops progress events into the mailbox via `progress_callback`.
  3. `event_stream` repeatedly checks the mailbox and sends each event to the browser as `data: {...}` (this format is called Server-Sent Events).
  4. At the end it sends a `complete` event with the report, or an `error` event.

### `frontend/`: what you see

- **`index.html`**: the page: header with a "Ready" dot, a text box for the topic, a "Start Research" button, a progress list, a result area and an error box.
- **`app.js`**:
  - counts characters as you type;
  - when you click the button, it checks that the topic is not empty and then requests `/research?topic=...`;
  - reads the answer piece by piece, splits it at blank lines, and turns each `data:` line into an event;
  - for each event it adds a line to the activity list (✓ or ●), or on `complete` shows the report, or on `error` shows the message;
  - `renderReport` turns Markdown headings, bullets and bold text into HTML, and `escapeHtml` stops any text from being treated as page code.
- **`style.css`**: colours, spacing and the dark purple look. It has no logic.

## 3. Key concepts

- **Tool-calling loop**: the model chooses a tool, the code runs it, and the result goes back to the model. This repeats until there is enough.
- **Verification step**: a second model call checks that the evidence supports each finding before it is trusted.
- **Server-Sent Events (SSE)**: one long web request through which the server keeps pushing small updates, so the page can show live progress.
- **Thread plus queue**: the slow agent runs in a background thread. The queue carries events safely back to the async web code.
- **Context protection**: webpages are shortened before they go back to the model, since a small model has a small memory.
- **Local-first**: Ollama and DuckDuckGo mean no paid keys.

## 4. Run it

```bash
# 1. Install the model and start Ollama
ollama pull qwen3:4b

# 2. From the repo root, activate the venv and install what this folder uses
source .venv/bin/activate
pip install "fastapi[standard]" ollama requests beautifulsoup4 pydantic

# 3. Start the server from THIS folder
cd 21_AI_Research_Agent_Platform
uvicorn main:app --reload --port 8001
```

Open `http://127.0.0.1:8001`, type a topic and press **Start Research**.

Why `--port 8001`? Plain `uvicorn` uses port 8000. If another program already holds it (for example the Day 13 weather server), you get `[Errno 48] Address already in use`. Find the holder with `lsof -nP -iTCP:8000 -sTCP:LISTEN`, or just pick another port.

Quick tests:

```bash
curl http://127.0.0.1:8001/health
curl -X POST http://127.0.0.1:8001/chat -H "Content-Type: application/json" \
  -d '{"message":"Benefits of solar energy"}'
```

Run `main:app` from inside this folder: it serves `frontend/` by a relative path, so starting it from elsewhere fails.

## 5. Interview Q&A

**Why stream progress instead of waiting for the final answer?** The run takes tens of seconds to minutes. Live events show that it is working, and let the user see which tool is in use.

**Why a thread and a queue?** The agent code is blocking (it waits for the model and the internet). Running it in a thread keeps the server responsive, and `loop.call_soon_threadsafe` hands events to the async side safely.

**Why verify notes?** Small models can invent facts. A second pass that compares the evidence with the claim filters out unsupported notes before the report.

**Why truncate webpages?** A 4B model has a short effective context. Long pages push out the instructions and cause it to wander.

**Why SSE and not WebSockets?** Updates only go one way, from server to page. SSE is simpler and works over ordinary HTTP.

## 6. Known limitations (found while documenting)

- **No `requirements.txt` in this folder.** Install the packages listed above by hand.
- **Verification is lenient.** If the model's JSON cannot be parsed, `verify_finding` returns `supported: True`. The matching in `mark_note_verified` is loose, and as a last resort it ticks the first unticked note. So "verified" is weaker than it sounds.
- **Notes are one global list.** Two users researching at once would mix their notes, and each new run clears the box.
- **The report is written twice on `/research`.** `research_agent` already produces the report, then `run_pipeline` in `main.py` calls `generate_report` again. This costs an extra model call.
- **`POST /chat` can fail on a failed run.** `research_agent` returns `None` when it ends without findings, which then fails validation of `ChatResponse` and gives a 500 error.
- **`StreamEvent` is unused.** The events are plain dictionaries.
- **`MODEL` is set in two places** (`agent.py` and `tools.py`).
- **CORS allows every origin**, and there is no rate limit, timeout or authentication. Fine for a local demo, not for the public internet. Day 20 shows how to add those.
- **DuckDuckGo's HTML page can change or block automated requests**, which makes search return an error entry.
- **The `.pyc` cache folder `__pycache__`** is not ignored by git unless `.gitignore` lists it.

## 7. Cheat sheet

```text
Start      uvicorn main:app --reload --port 8001   (inside 21_AI_Research_Agent_Platform)
Page       http://127.0.0.1:8001
Live run   GET /research?topic=...   (Server-Sent Events)
One shot   POST /chat  {"message": "..."}
Health     GET /health
Loop       plan -> search_web -> read_webpage -> add_research_note -> verify -> report
Stops at   2 verified notes (or 1 after step 6, or 15 steps in /research, 10 in /chat)
Port busy  lsof -nP -iTCP:8000 -sTCP:LISTEN   then kill <PID> or use another port
```
