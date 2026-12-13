# Day 18: AI Research Agent (Plan, Search, Read, Note, Verify, Report)

**Theme:** a complete **autonomous research agent**. Given a question, it makes a plan, searches the web, reads pages, stores findings as notes, **verifies** each finding with a second LLM check, and finally writes a structured report using **only verified findings**. It uses the `ollama` Python library directly, with native tool calling.

## 1. Pitch

> "On day 18 I built a research agent that does not trust itself. A planner LLM first writes numbered research steps. Then an agent loop lets the model call tools: `search_web`, `read_webpage`, `add_research_note`, `verify_finding` and `get_research_notes`. Every finding is stored with its evidence, and a separate verification call (JSON output) decides whether the evidence really supports it. The agent cannot finish with zero verified findings; if it tries, the loop pushes it back to work. The final report is written only from verified notes, with a no-invented-sources rule."

## Explained Simply (for everyone, even kids)

**The idea:** a student writing a school report who has to **prove every fact**.
1. First the student writes a **to-do list** ("find uses, find benefits, find problems").
2. The student **searches the internet** and **reads** a page.
3. When they find a fact, they write it on a **note card** together with the sentence that proves it.
4. A **teacher** looks at each card and asks: "Does this proof really support the fact?" If yes, the card gets a **green tick**.
5. The student may only finish when there is **at least one ticked card**.
6. At the end, the report is written **using only ticked cards**, so nothing is made up.

```mermaid
flowchart TD
    A["🧑 You ask a research question"] --> B["📝 Make a to-do list (plan)"]
    B --> C["🧠 Student decides the next action"]
    C --> D["🔎 Search the web"]
    D --> E["📖 Read a page"]
    E --> F["🗒️ Write a note card: fact + proof"]
    F --> G["👩‍🏫 Teacher checks: does the proof support the fact?"]
    G -- "yes ✅" --> H["Card gets a green tick"]
    G -- "no ❌" --> C
    H --> I{"Any ticked cards, and student says done?"}
    I -- "no" --> C
    I -- "yes" --> J["📄 Write the report from ticked cards only"]
    J --> K["🖥️ You read the report"]
```

| Word | What it means |
|---|---|
| **Agent loop** | Think, use a tool, look at the result, repeat |
| **Tool calling** | The AI asks the program to run a function (search, read, ...) |
| **Research note** | A saved fact with its source and its proof (evidence) |
| **Verification** | A second AI check that the proof really supports the fact |
| **Grounded report** | A report that uses only checked facts |
| **Guard rail** | A rule in the code that stops the AI from finishing too early |

## Architecture and Workflow

### Complete architecture

```
                              YOU:  python3 test_agent.py
                                         │ request (research question)
                                         ▼
┌──────────────────────────────── test_agent.py ───────────────────────────────────────┐
│ 1. research_agent(request, max_steps=100)                                             │
│ 2. get_verified_research_notes()   ── none? print message and stop                    │
│ 3. generate_report(request, verified_notes)  ──►  print FINAL RESEARCH REPORT         │
└───────────────┬──────────────────────────────────────────────┬───────────────────────┘
                ▼                                              ▼
┌────────────────────────────── agent.py ──────────────┐  generate_report()
│ create_research_plan()  LLM ──► numbered steps       │  LLM writes 7 sections
│ research_agent():  messages = [system, user+plan]    │  using verified notes only
│   loop (max_steps):                                  │
│     response = chat(model, messages, tools=TOOLS) ◄──┼──── Ollama  (qwen3:4b)
│     no tool call?  verified notes exist?             │
│         yes ─► finish      no ─► "you MUST use a tool" and continue
│     tool call ─► AVAILABLE_TOOLS[name](**args) ─► result appended as observation
└───────────────────────────┬──────────────────────────┘
                            ▼ calls
┌────────────────────────────── tools.py ─────────────────────────────────────────────┐
│ search_web(query, max_results)      DuckDuckGo HTML results  ─► [{title,url,snippet}] │
│ read_webpage(url)                   download page, strip scripts, first 12000 chars   │
│ add_research_note(source, finding, evidence)  ─► research_notes[] (verified=False)    │
│ get_research_notes()                copy of all notes                                 │
│ verify_finding(source, finding, evidence)  ─► LLM JSON {supported, explanation}       │
│        └─ if supported ─► mark_note_verified(source, finding)  (verified=True)        │
│ get_verified_research_notes()       only notes with verified=True                     │
│                                                                                       │
│ research_notes = [ {source, finding, evidence, verified}, ... ]   (in memory)         │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant T as test_agent.py
    participant A as agent loop
    participant L as Ollama LLM
    participant W as Web tools
    participant N as research_notes
    U->>T: run script
    T->>A: research_agent(request)
    A->>L: create_research_plan
    L-->>A: numbered plan
    loop until verified findings exist or max_steps
        A->>L: chat(messages, tools)
        L-->>A: tool call, for example search_web
        A->>W: search_web / read_webpage
        W-->>A: results or page text
        A->>L: chat(messages with observation)
        L-->>A: add_research_note
        A->>N: store note (verified False)
        A->>L: chat(messages)
        L-->>A: verify_finding
        A->>L: JSON check of evidence
        L-->>A: supported true
        A->>N: mark note verified
    end
    L-->>A: plain text (no tool call), verified notes exist
    A-->>T: research finished
    T->>N: get_verified_research_notes
    T->>L: generate_report(verified notes)
    L-->>T: structured report
    T-->>U: FINAL RESEARCH REPORT
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on. The loop part repeats several times in a real run; if the model tries to finish before any note is verified, the agent adds a "you MUST call a tool" message and continues.

### The tools the LLM can use

| Tool | Input | Output |
|---|---|---|
| `search_web` | `query`, `max_results` | list of `{title, url, snippet}` |
| `read_webpage` | `url` | page text (max 12000 characters) or an error dict |
| `add_research_note` | `source`, `finding`, `evidence` | `{"status": "stored"}` |
| `get_research_notes` | none | all notes |
| `verify_finding` | `source`, `finding`, `evidence` | `{"supported": bool, "explanation": str}`; marks the note verified when supported |

`get_verified_research_notes` is used by the program, not offered to the model.

### Finish rules (why the agent is trustworthy)

| Situation | What happens |
|---|---|
| Model asks for a tool | The tool runs; its result is appended as an observation |
| Model gives text and verified notes exist | Research is complete |
| Model gives text but **no** verified notes | It is told to keep working and the loop continues |
| Unknown tool name or a tool crashes | The error text is fed back to the model; the loop continues |
| `max_steps` reached | A "maximum steps" message is returned |
| No verified notes after research | `test_agent.py` prints a message and stops (no report) |

### Build it yourself (8 steps)

1. Install and pull the model: `pip install ollama requests beautifulsoup4`, `ollama pull qwen3:4b`.
2. `tools.py`: `search_web` (requests plus BeautifulSoup) and `read_webpage` (remove `script`/`style`, cut to 12000 characters). Test them with `test_tools.py`.
3. Add `research_notes = []`, `add_research_note`, `get_research_notes`, `get_verified_research_notes`.
4. Add `verify_finding`: `chat(..., format="json")`, parse with `json.loads`, call `mark_note_verified` when `supported` is true.
5. `agent.py`: a `TOOLS` list (passed to `chat(tools=...)`) and an `AVAILABLE_TOOLS` dict (name to function).
6. `create_research_plan` (plain `chat` call), then `research_agent`: the loop, with the "no verified notes yet" guard rail.
7. `generate_report`: a system prompt that forbids invented facts, plus the verified notes as input.
8. `test_agent.py`: run the agent, check for verified notes, print the report.

```python
response = chat(model=MODEL, messages=messages, tools=TOOLS)
messages.append(response.message)
for call in response.message.tool_calls or []:
    result = AVAILABLE_TOOLS[call.function.name](**call.function.arguments)
    messages.append({"role": "tool", "content": str(result), "tool_name": call.function.name})
```

## 2. Files

| File | Purpose |
|---|---|
| `tools.py` | The toolbox: web search, page reader, note storage, verification |
| `agent.py` | `create_research_plan`, `research_agent` (the loop) and `generate_report` |
| `test_agent.py` | Main script: runs the agent, then prints the final report |
| `test_tools.py` | Quick manual test of `search_web` and `read_webpage` (no LLM) |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `{ }` with labels is a form, `[ ]` is a list, `try / except` means "try this; if it fails, do that instead of crashing", `for x in items:` repeats for each item.

**Big idea:** a student writing a report who must **prove every fact**. The student makes a to-do list, searches the web, reads pages, writes each fact on a **note card with its proof**, and a **teacher** (a second AI call) ticks each card only if the proof really supports the fact. The final report may use **ticked cards only**. This day talks to the AI through the `ollama` library directly, which can hand the AI a list of jobs (tools) to call.

### `tools.py`: the student's toolbox

**The note-card box:** `research_notes = []` is an empty list kept in the computer's memory. It is lost when the program ends.

**`search_web(query, max_results=5)`**: find pages on the internet.
- `int(max_results)`: AIs sometimes send the number `3` as the text `"3"`, so it is converted.
- `requests.get(...)` visits DuckDuckGo's plain search page with your words (`params={"q": query}`), pretending to be a browser (`User-Agent`), giving up after 20 seconds. `raise_for_status()` turns a failed visit (error pages) into an error.
- `BeautifulSoup(...)` is a tool that reads a web page's code and lets you pick out pieces. `soup.select(".result")[:max_results]` takes the first few **result blocks**.
- For each block it picks the title, the link and the snippet (`select_one`). **If there is no link, `continue`** skips it (probably an advert). Missing pieces become empty text `""` using `x if something else ""`.
- It returns a list of small forms `{"title", "url", "snippet"}`.
- Note: DuckDuckGo often answers scripts with a "are you a robot?" page that has no results; then the list is empty.

**`read_webpage(url)`**: read one page.
- Fix the address: one starting with `//` gets `https:` added. DuckDuckGo wraps real links in a redirect, so the real address is dug out of the `uddg` part of the link (`urlparse`, `parse_qs`).
- `try: ... except requests.exceptions.RequestException as e:` visits the page; if that fails, it **returns the error as a normal result** `{"status": "error", ...}` instead of crashing, so the agent can see it and try another source.
- `soup(["script", "style", "noscript"])` finds the parts that are code or decoration, and `element.decompose()` deletes them. `get_text("\n", strip=True)` keeps the readable words only.
- `text[:12000]` keeps only the **first 12,000 characters** so one page cannot overflow the AI's reading limit.

**`add_research_note(source, finding, evidence)`**: write a note card with three fields: where it came from, the fact, and the proof. It always starts with `"verified": False`. The long docstring says "accepts exactly three arguments... Do not use title or summary" because **the AI reads that label**, and without it small models invent argument names. It returns `{"status": "stored"}`.

**`get_research_notes()`**: returns **copies** of all cards (`note.copy()`), so nobody changes the originals by accident.

**`mark_note_verified(source, finding)`**: finds the card with the same source **and** the same finding text and sets `verified` to `True`. If the AI reworded the finding, no card matches and it returns `not_found`.

**`verify_finding(source, finding, evidence)`**: the **teacher**.
```python
response = chat(model=MODEL, messages=[system: "Determine whether the supplied evidence supports the supplied finding. Return JSON with exactly two fields: supported and explanation.", user: source, finding, evidence], format="json")
result = json.loads(response.message.content)
if result["supported"]:
    mark_note_verified(source, finding)
return result
```
A separate AI call sees **only the claim and its proof** and answers in JSON (a labelled form written as text; `format="json"` forces valid JSON). `json.loads` turns it into a form the program can read. If `supported` is true, the card gets its green tick.

**`get_verified_research_notes()`**: returns copies of only the ticked cards (`if note.get("verified", False)`). The program uses this; the AI is not given it.

### `agent.py`: the student's brain and the report writer

**Two lists of tools:**
```python
AVAILABLE_TOOLS = {"search_web": search_web, ...}   # name -> the real job
TOOLS = [search_web, read_webpage, add_research_note, get_research_notes, verify_finding]
```
`TOOLS` is shown to the AI as "jobs you may ask for" (Ollama builds each job's order form from its name, inputs and docstring). `AVAILABLE_TOOLS` is the program's lookup table that turns the name the AI writes into the real job.

**`create_research_plan(user_request)`**: one plain AI call, "return only the numbered research steps". This is the to-do list.

**`research_agent(user_request, max_steps=100)`**: the loop.
1. Make the plan and print it.
2. Start the conversation list `messages` with the instructions ("search, read, extract findings, call `add_research_note`, then `verify_finding`; do not finish with zero verified findings; do not invent sources") and the request plus plan. This list **grows every round** and is the agent's memory within the run.
3. `for step in range(max_steps):` repeat, at most 100 times:
   - Ask the AI what to do next, offering the tools: `chat(model, messages, tools=TOOLS)`. Add its reply to `messages`.
   - **If the AI asked for no tool** (it wants to finish): check `get_verified_research_notes()`. If there is at least one ticked card, research is complete and the loop returns. **If not, this is the guard rail:** print a warning, add a firm message ("You MUST perform another research action now... call a tool") and `continue` to the next round.
   - **If the AI asked for tools:** for each request, read the tool's name and arguments (`tool_call.function.name`, `tool_call.function.arguments`), look the job up in `AVAILABLE_TOOLS`, and run it with `tool_function(**arguments)`. (`**arguments` means "unpack this labelled form as the job's inputs".)
     - Unknown name → the result is the text `Unknown tool: ...`.
     - The job crashes → `except Exception` makes the result an error form and prints it.
     - Either way, the result is appended to `messages` with `"role": "tool"`, so the AI sees what happened and can adapt.
4. If the loop ends without a clean finish, it returns the message "reached its maximum number of steps".

**`generate_report(user_request, verified_notes)`**: first it flattens the ticked cards into plain text blocks (a one-line `for` inside `[ ... ]` builds one block per card, then `"\n\n".join(...)` glues them). The AI is then told: write a structured report **using only the supplied verified findings; do not invent facts or sources; say so if a section lacks material**, with seven sections (Executive Summary, Introduction, Key Findings, Analysis, Limitations, Conclusion, Sources) and **no URLs that were not provided**.

### `test_agent.py`: where you start the whole thing

1. `request = "Research the role of AI agents in software development..."` is the question.
2. `research_agent(request, max_steps=100)` does the research (the cards are kept inside `tools.py`, so the returned text is not needed).
3. `get_verified_research_notes()` collects the ticked cards. If there are none, print a message and `raise SystemExit` (stop; no report is written from nothing).
4. Otherwise `generate_report(...)` writes the report and it is printed under **FINAL RESEARCH REPORT**.

It can take a long time on a local model because there are many AI calls.

### `test_tools.py`: check the web tools without the AI

Searches for "AI agents software development" (3 results), prints each title, link and snippet, then, if anything was found, reads the first page and prints its first 2,000 characters (`text[:2000]`). If nothing is printed after "SEARCH RESULTS", the search was probably blocked.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Native tool calling** | Python functions are passed to `chat(tools=[...])`; Ollama builds the schema from the signature and docstring |
| **Plan then act** | A cheap planning call gives the loop direction |
| **Grounding / evidence** | Every finding is stored with the text that supports it |
| **LLM-as-verifier** | A second call with JSON output checks claim against evidence |
| **Guard rail** | Code refuses a premature finish and tells the model to continue |
| **Tool errors as data** | Failures return an error dict so the agent can recover |
| **Context cap** | Pages are cut to 12000 characters |
| **Exact argument names** | The `add_research_note` docstring spells out the arguments so the model does not invent `title` or `summary` |

## 4. Run it

```bash
cd 18_AI_research_agent
pip install ollama requests beautifulsoup4
ollama pull qwen3:4b
python3 test_tools.py     # optional: check the search and page reader first
python3 test_agent.py     # full run; slow on a local model, with many LLM calls
```

## 5. Interview Q&A

**Q: How do you stop the agent from hallucinating sources?**
Findings must be stored with evidence and verified by a separate call, and the report is generated only from verified notes with a "do not invent sources" instruction.

**Q: Why verify with a second LLM call?**
The model that wrote a finding is biased towards it. A fresh call with only the claim and the evidence gives a more independent check.

**Q: What if the model tries to finish early?**
The loop checks `get_verified_research_notes()`. If it is empty, the model gets a message telling it to call a tool and the loop continues.

**Q: Why return errors instead of raising them?**
An exception would end the run. An error dict becomes an observation, and the model can try another source.

**Q: What are the weaknesses?**
Verification can still be wrong (small model, one call), notes live only in memory, and the finding text must match exactly for `mark_note_verified` to find the note.

## 6. Known limitations
- `search_web` scrapes DuckDuckGo's HTML page, which often answers scripts with a bot-check page and no results. Then it returns an empty list and the agent has nothing to read. A search library such as `ddgs` is more reliable.
- Notes are lost when the program ends (a plain Python list).
- `mark_note_verified` needs the exact same `source` and `finding` text; if the model rewords the finding, the status is `not_found` and the note stays unverified.
- `verify_finding` uses `json.loads` and reads `result["supported"]`, so a malformed reply raises an error (the loop catches it and reports it to the model).
- `max_steps=100` is generous; with a slow local model a run can take a very long time.
- The agent finishes with just one verified finding; there is no minimum number.
- `get_verified_research_notes` is not given to the model, so it cannot see which notes are verified.
- `qwen3:4b` is small and sometimes ignores tools or repeats steps.

## 7. Cheat sheet
```
plan = create_research_plan(question)
loop: chat(messages, tools) -> tool call? run it, append result : verified notes? finish : "keep working"
tools: search_web -> read_webpage -> add_research_note -> verify_finding (-> verified=True)
report = generate_report(question, get_verified_research_notes())
Day 9 = basic agent loop.  Day 18 = research agent with evidence and verification.
```
