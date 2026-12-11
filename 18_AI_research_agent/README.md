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
