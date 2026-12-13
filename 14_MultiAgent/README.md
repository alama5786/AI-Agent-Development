# Day 14: Multi-Agent System (Manager + Research, Coding and Reviewer Agents)

**Theme:** instead of one agent doing everything, build a **team of specialist agents** coordinated by a **manager**. The team researches, writes code, reviews it and revises it until it is approved.

## 1. Pitch

> "On day 14 I built a manager-and-workers multi-agent system. A Research Agent gathers background, a Coding Agent writes Python, and a Reviewer Agent checks it and replies in JSON with `approved` or `needs_revision`. A Manager Agent reads a shared state and decides which worker acts next. When the reviewer asks for changes, the feedback goes back to the Coding Agent, and a `MAX_REVISIONS` limit stops endless loops. I also wrote a small demo showing why independent agents can run in parallel with `asyncio.gather`."

## Explained Simply (for everyone, even kids)

**The idea:** imagine a small **software company** with four people:
- the **Researcher** reads up on the topic,
- the **Programmer** writes the code,
- the **Checker** tests the work and says "good" or "fix this",
- the **Boss** decides who works next.

**How it goes:** the Boss asks the Researcher first. Then the Programmer writes code using the notes. The Checker looks at it. If the Checker says "fix this", the Programmer tries again using the comments. When the Checker says "good" (or after 3 tries), the Boss ends the job.

**Everyday picture:** a school project team. One finds facts, one writes the report, one proof-reads, and the teacher-leader says who goes next.

```mermaid
flowchart TD
    A["🧑 You give a task"] --> B["👔 Boss looks at the whiteboard"]
    B --> C{"Who should work next?"}
    C -- "no notes yet" --> D["🔎 Researcher finds facts"]
    C -- "notes, but no code" --> E["💻 Programmer writes code"]
    C -- "code not checked" --> F["🧐 Checker reviews the code"]
    D --> B
    E --> B
    F --> G{"Checker says?"}
    G -- "fix this" --> B
    G -- "good, or too many tries" --> H["✅ Boss ends the job"]
    H --> I["🖥️ You see notes, code and verdict"]
```

| Word | What it means |
|---|---|
| **Agent** | One AI helper with a single job and its own instructions |
| **Multi-agent** | A team of agents working together |
| **Manager / supervisor** | The agent that decides who works next |
| **Shared state** | The whiteboard everyone writes their results on |
| **Parallel** | Doing several jobs at the same time instead of one after another |

## Architecture and Workflow

### Architecture

```
                         ┌────────────────────────── main.py ──────────────────────────┐
                         │ ask task ─► run_manager(task) ─► print research, code, review │
                         └───────────────────────────────┬──────────────────────────────┘
                                                         ▼
┌───────────────────────────────────── manager.py ──────────────────────────────────────┐
│  run_manager()  ── loop ──►  choose_worker(state)  ── LLM reads state + rules ──►      │
│                                  one word: research | coding | review | finish         │
│        │                                                                              │
│        ├── "research" ─► research_agent.research(task)           ─► state["research"] │
│        ├── "coding"   ─► coding_agent.write_code(task, research, feedback) ─► state["code"]
│        ├── "review"   ─► reviewer_agent.review(task, code)  ─► state["review"] (JSON) │
│        └── "finish"   ─► leave the loop                                               │
└───────────────────────────────────────────┬───────────────────────────────────────────┘
                                            ▼ reads and writes
                    state.py   { task, research, code, review, history[], revision_count }
                    (the shared whiteboard; agents never call each other directly)

 Every agent = one LLM call with a role prompt.  Model and server come from .env.
 parallel_demo.py = separate demo of asyncio.gather (no LLM).
```

### Workflow (numbered in order)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant M as Manager
    participant S as Shared state
    participant R as Research Agent
    participant C as Coding Agent
    participant V as Reviewer Agent
    U->>M: task
    M->>S: create_state(task)
    M->>M: choose_worker returns research
    M->>R: research(task)
    R-->>S: notes saved in research
    M->>M: choose_worker returns coding
    M->>C: write_code(task, research, no feedback)
    C-->>S: code saved, review cleared
    M->>M: choose_worker returns review
    M->>V: review(task, code)
    V-->>S: JSON status and feedback
    alt status is needs_revision and limit not reached
        M->>C: write_code(task, research, feedback)
        C-->>S: improved code
        M->>V: review again
        V-->>S: new verdict
    end
    M->>M: choose_worker returns finish
    M-->>U: research, final code, review
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Manager decision rules

| Situation in the state | Manager chooses |
|---|---|
| Research is empty | `research` |
| Research exists, code is empty | `coding` |
| Code exists, no review yet | `review` |
| Review is `needs_revision` and revisions are below the limit | `coding` |
| Review is `approved`, or the limit is reached | `finish` |

### Example run: "write a function to check if a number is prime"

| Step | Worker | What is stored |
|---|---|---|
| 1 | `research` | notes about primes and trial division |
| 2 | `coding` | first version of `is_prime()` (revision_count = 1) |
| 3 | `review` | `{"status": "needs_revision", "feedback": "handle n < 2"}` |
| 4 | `coding` | corrected code using the feedback (revision_count = 2); old review cleared |
| 5 | `review` | `{"status": "approved", ...}` |
| 6 | `finish` | loop ends, `main.py` prints research, code and review |

### Build it yourself (7 steps)

1. Create `.env` with `BASE_URL`, `API_KEY` and `MODEL`.
2. `state.py`: `create_state(task)` returns a dict with `task`, `research`, `code`, `review`, `history`, `revision_count`.
3. `research_agent.py`: one LLM call with a "You are a Research Agent" prompt; return the text.
4. `coding_agent.py`: `write_code(task, research, feedback="")`; the prompt includes the reviewer feedback so it can fix problems.
5. `reviewer_agent.py`: ask for **only JSON** `{"status", "feedback"}` and parse it with `json.loads`.
6. `manager.py`: `choose_worker(state)` sends the state and the decision rules to the LLM and returns one word. `run_manager()` loops: call the chosen worker, save its output into the state, repeat until `finish`.
7. `main.py`: read a task, call `run_manager`, print the three outputs.

```python
while True:
    worker = choose_worker(state)          # the manager LLM names the next worker
    if worker == "research": state["research"] = research(state["task"])
    elif worker == "coding": state["code"] = write_code(state["task"], state["research"], feedback)
    elif worker == "review": state["review"] = review(state["task"], state["code"])
    elif worker == "finish": break
```

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: asks for a task and prints research, code and review |
| `manager.py` | Manager Agent: `choose_worker()` and the `run_manager()` loop, `MAX_REVISIONS = 3` |
| `research_agent.py` | `research(task)`: concise background notes |
| `coding_agent.py` | `write_code(task, research, feedback)`: writes or revises code |
| `reviewer_agent.py` | `review(task, code)`: returns `{"status", "feedback"}` as a dict |
| `state.py` | `create_state(task)`: the shared state dict |
| `parallel_demo.py` | Sequential versus parallel timing demo with `asyncio` (no LLM) |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `{ }` with labels is a form, `[ ]` is a list, `while True:` repeats until a `break`.

**Big idea:** instead of one AI doing everything, there is a **small company**. The **Researcher**, the **Coder** and the **Reviewer** each do one job. A **Manager** (also an AI) looks at the shared whiteboard and says who should work next. Each worker is simply **one AI call with a job description** ("You are a Research Agent...").

### `state.py`: the shared whiteboard

```python
def create_state(task):
    return {
        "task": task,
        "research": "",
        "code": "",
        "review": "",
        "history": [],
        "revision_count": 0
    }
```

A form with six boxes, empty at the start: the `task` you asked for, the `research` notes, the `code`, the `review` verdict, the `history` (the order in which workers have acted) and `revision_count` (how many times the Coder has written code). The workers never speak to each other; they only read from and write to this board, passed along by the Manager.

### `research_agent.py`: worker 1, the Researcher

`research(task)` builds a message "You are a Research Agent... give important concepts, key facts and relevant examples; keep it concise and useful for another AI agent", sends it to the AI and returns the reply text. The notes are written **for the next AI**, not for a human, so they are short.

### `coding_agent.py`: worker 2, the Coder

```python
def write_code(task, research, feedback=""):
    prompt = f"""You are a Coding Agent.
    Task: {task}
    Research: {research}
    Previous Reviewer Feedback: {feedback}
    If reviewer feedback is provided, correct the identified problems.
    Return: 1. Short explanation 2. Complete Python code"""
```

It receives the task and the research notes. `feedback=""` means "if no feedback is given, use an empty text". On the first attempt there is none; on later attempts the Reviewer's complaints are pasted in, and the AI is told to **fix those problems**. That is how the code improves.

### `reviewer_agent.py`: worker 3, the Reviewer

`review(task, code)` asks the AI to check correctness, syntax, logic, missing issues and improvements, and to answer in **exactly this shape** (JSON, a labelled form written as text):

```
{"status": "approved", "feedback": "The solution is correct."}
or
{"status": "needs_revision", "feedback": "Explain what needs to be changed."}
```

`json.loads(result)` turns that text into a form the program can read. Using a fixed shape instead of free writing lets the code branch on `status` reliably. If the AI adds extra words, this step fails, so the prompt insists on "ONLY valid JSON".

### `manager.py`: the boss

**`choose_worker(state)`**: shows the AI the whole whiteboard (task, research, code, review, history, revision count, the maximum) and a list of **decision rules**:
- no research yet → `research`;
- research but no code → `coding`;
- code but no review → `review`;
- review says `needs_revision` and revisions remain → `coding` again, then `review` again;
- review says `approved`, or the revision limit is reached → `finish`.

It must answer with **one word**. `.strip().lower()` tidies the reply (` Coding\n` → `coding`).

**`run_manager(task)`**: the loop.

```python
state = create_state(task)
while True:
    worker = choose_worker(state)
    if worker == "research":
        state["research"] = research(state["task"])
    elif worker == "coding":
        ... write code, add feedback if a review exists ...
    elif worker == "review":
        state["review"] = review(state["task"], state["code"])
    elif worker == "finish":
        break
    else:
        raise ValueError(f"Unknown worker: {worker}")
return state
```

- Each round: ask who is next, run that worker, store the result on the whiteboard, and note it in `history` (`append`).
- **Coding step details:** if a review exists and the revision count has reached `MAX_REVISIONS` (3), stop (`break`). Otherwise take the earlier `feedback` (`state["review"].get("feedback", "")`), add 1 to `revision_count`, write the code, then **clear the old review** (`state["review"] = ""`). The empty review tells the Manager the new code has not been checked yet, so `review` comes next.
- The limit is enforced **in code** as well as in the prompt, so a picky Reviewer cannot cause an endless loop.
- If the AI returns anything else, the program stops with an error rather than guessing.

### `main.py`: where you start it

Prints a title, asks "Enter your task:", calls `run_manager(task)` and prints the three results from the whiteboard: `RESEARCH`, `CODE` and `REVIEW`.

### `parallel_demo.py`: why run agents at the same time? (no AI used)

Three pretend agents just wait (`asyncio.sleep`) for 3, 2 and 4 seconds.

- **One after another** (`run_sequential`): each `await` finishes before the next line starts, so the times add up: about **9 seconds**.
- **Together** (`run_parallel`): `asyncio.gather(...)` starts all three at once and waits for the slowest, about **4 seconds**. The results come back in the order they were listed.
- `time.perf_counter()` is a stopwatch; `f"{elapsed:.2f}"` shows the time with two decimals.

The real Manager is still one-at-a-time because each of its steps needs the result of the one before. Parallel running only helps when jobs are **independent**.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Specialist agents** | Each agent has one narrow role and prompt, which usually works better than one agent doing everything |
| **Manager (supervisor) pattern** | A central agent routes work to workers and decides when the job is done |
| **Shared state** | Agents communicate only through one dict, which keeps the system simple to trace |
| **Reflection loop** | write, review, revise: the reviewer's feedback improves the next attempt |
| **Structured output** | The reviewer returns JSON so the code can branch on `status` |
| **Termination conditions** | `approved` or `MAX_REVISIONS`, checked in the prompt and again in code |
| **Parallelism** | `asyncio.gather` runs independent agents together; total time is that of the slowest one |

## 4. Run it

```bash
cd 14_MultiAgent
python3 parallel_demo.py     # no LLM; compare ~9 s sequential with ~4 s parallel
python3 main.py              # try: "write a Python function to check if a number is prime"
```
`main.py` makes several LLM calls (manager decisions plus each worker), so it can take a few minutes on a local model.

## 5. Interview Q&A

**Q: Why use several agents instead of one?**
Small, focused prompts are easier to write, test and improve, and an independent reviewer catches mistakes the author misses.

**Q: How do the agents share information?**
Through a shared state dict that the manager updates. The agents themselves never call each other.

**Q: How do you prevent an endless revise loop?**
`MAX_REVISIONS` is stated in the manager prompt and also enforced in code. The coding branch refuses to run again once the limit is reached.

**Q: Why must the reviewer return JSON?**
The program needs to branch on `approved` versus `needs_revision`. Free text cannot be checked reliably.

**Q: When would you run agents in parallel?**
When their tasks are independent, such as research, technology and market analysis. In this project coding depends on research and review depends on code, so the manager runs them one after another.

**Q: Why is the manager an LLM and not just if/else?**
An LLM can handle unexpected situations. The trade-off is cost, speed and the risk of an invalid answer, so a plain if/else router would be faster and fully predictable for these fixed rules.

## 6. Known limitations
- `review()` uses `json.loads`, which fails if the model wraps the JSON in text or code fences.
- The manager must answer with exactly one of four words. If it adds punctuation (for example `finish.`), `run_manager` raises `ValueError: Unknown worker`.
- `revision_count` counts every coding run, including the first draft, so `MAX_REVISIONS = 3` allows the first draft plus two revisions.
- If the limit stops the loop, the last review may still be `needs_revision` and the code is returned anyway.
- All steps run sequentially; `parallel_demo.py` is not connected to the manager.
- The system never executes the generated code, so "review" is the model's opinion, not a test run.

## 7. Cheat sheet
```
state = create_state(task)
loop: worker = manager.choose_worker(state)
      research -> state.research | coding -> state.code | review -> state.review | finish -> stop
review.status == "needs_revision" -> feedback goes to coding -> review again (max 3 coding runs)
Day 9-13 = one agent + tools.  Day 14 = a team of agents + a manager.
```
