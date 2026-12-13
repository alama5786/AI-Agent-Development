# Day 11: Long-Term Memory (Remember Across Runs)

**Theme:** give the agent a **persistent semantic memory** in SQLite. Before planning, it **recalls** relevant past memories. After answering, it **saves** the conversation and any durable fact about the user.

## 1. Pitch

> "On day 11 I gave the agent memory that survives restarts. Every conversation is stored in `memory.db` together with an embedding vector. When a new request arrives, I embed it, rank the stored memories by cosine similarity and inject the top matches into the state, so the planner and answer writer can use them. After the answer, a memory extractor LLM decides whether the exchange contains a lasting fact (a goal, skill or preference) and, if so, saves it as a separate memory."

## Explained Simply (for everyone, even kids)

**The idea:** until now, the agent forgot everything when you closed it. Now it has a **diary that is saved on the computer**, so it can remember you tomorrow.

**How:** before doing anything, the program flips through the diary and finds pages that match your question ("what is my name?" finds the page "my name is Aziz"). After answering, it writes the chat in the diary. It also asks the AI, *"Was there something important about this person worth remembering for a long time?"* If yes, it writes just that fact.

**Everyday picture:** a friend who jots notes after meeting you ("Aziz is learning AI") and checks the notes before the next meeting.

```mermaid
flowchart TD
    A["🧑 You say something"] --> B["📖 Look in the diary for related notes"]
    B --> C["🤖 Agent does the job, using the notes"]
    C --> D["💬 Give you the answer"]
    D --> E["✍️ Write this chat in the diary"]
    E --> F{"🤖 Is there an important fact about you?"}
    F -- "yes" --> G["⭐ Write the fact in the diary"]
    F -- "no" --> H["Done"]
    G --> H
```

| Word | What it means |
|---|---|
| **Memory** | Information saved so it can be used later |
| **Database** | An organised file where the diary is kept |
| **Short-term memory** | The notebook for one job |
| **Long-term memory** | The saved diary that lasts between visits |

## Architecture and Workflow

### Architecture

```
                                  ┌────────────── memory.py ───────────────┐
                                  │ create_database()   save_memory()      │
                                  │ search_semantic_memories()             │
                                  │ save_semantic_memory()                 │
                                  │ create_embedding()  cosine_similarity()│
                                  └──────────┬───────────────────▲─────────┘
                                             │ SQL               │ embeddings
                                             ▼                   │ (nomic-embed-text)
                                  ┌────────────────────┐   ┌──────────────┐
                                  │ memory.db (SQLite) │   │ embedding    │
                                  │ id, user_message,  │   │ model server │
                                  │ assistant_message, │   └──────────────┘
                                  │ embedding JSON,    │
                                  │ created_at         │
                                  └────────────────────┘
        ▲ RECALL (start)           ▲ SAVE (end)
        │                          │
┌───────┴──────────────────────────┴───────────── loop.py ─────────────────────────────┐
│ 1 recall memories ─► state["memories"]                                                │
│ 2 task_planner (returns NONE for greetings / facts / memory questions)                │
│ 3 planner + executor loop (as day 10), planner also sees memories                     │
│ 4 on FINISH: format_answer ─► save_memory ─► memory_extractor ─► save_semantic_memory │
└───────────────────────────────────────────────────────────────────────────────────────┘
       (planner.py, task_planner.py, answer.py, executor.py, state.py, MCP server as day 10)
```

### Two kinds of memory

| Type | Function | What is stored |
|---|---|---|
| **Episodic** | `save_memory(user, assistant)` | The whole exchange |
| **Semantic** | `save_semantic_memory(fact)` | One distilled fact, e.g. "Aziz is learning AI agent engineering" |

### Workflow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant L as loop.py
    participant M as memory.py and memory.db
    participant T as task_planner
    participant P as planner and tools
    participant X as memory_extractor
    U->>L: request
    L->>M: search_semantic_memories(request, top_k 3)
    M-->>L: relevant past memories
    L->>L: add_memory to state
    L->>T: decompose_task(request)
    T-->>L: tasks, or NONE
    loop until FINISH or max_steps
        L->>P: planner(state) sees tasks and memories
        P-->>L: TASK and TOOL, or FINISH
        L->>P: execute tool, record observation
    end
    L->>L: format_answer(state)
    L->>M: save_memory(request, answer)
    L->>X: extract_memory(request, answer)
    X-->>L: fact or NONE
    L->>M: save_semantic_memory(fact) if not NONE
    L-->>U: final answer
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### How recall works (semantic search)

```
 query "What is my name?" ─► embedding vector
                                   │ cosine similarity with every stored vector
                                   ▼
   "my name is Aziz Alam"   0.82  ✔ kept      "I am learning MCP"   0.41  ✘ below threshold 0.50
                                   │ sort by score, keep top_k
                                   ▼
                       injected into state["memories"] ─► planner and answer prompts
```

Matching is by **meaning**, not keywords, so "What is my name?" finds "my name is Aziz".

### Build it yourself (7 steps)

1. Start from day 10.
2. Write `memory.py`: `create_database()` (one table with an `embedding TEXT` column), `create_embedding()`, `cosine_similarity()`.
3. Add `save_memory()`: embed `user + "\n" + assistant`, then `INSERT` with `json.dumps(embedding)`. Use `?` placeholders.
4. Add `search_semantic_memories()`: embed the query, `SELECT` all rows, `json.loads` each embedding, score, filter by `threshold`, sort descending, return `[:top_k]`.
5. Add `memories` and `add_memory()` to `state.py`, and show `state["memories"]` in the `planner` and `answer` prompts.
6. Teach `task_planner` to return `NONE` for greetings, personal facts, memory questions and general knowledge, and teach `planner` to return `FINISH` right away in those cases.
7. Write `memory_extractor.extract_memory()` (returns a fact or `NONE`). In `loop.py`, recall at the start and save at `FINISH`. Call `create_database()` once in `runner.py`.

```python
memories = search_semantic_memories(user_request, top_k=3)   # recall
for m in memories: add_memory(state, m)
...
save_memory(user_request, answer)                            # save
fact = extract_memory(user_request, answer)
if fact != "NONE": save_semantic_memory(fact)
```

## 2. Files

| File | Purpose |
|---|---|
| `memory.py` | SQLite storage, embeddings, similarity, save and search |
| `memory_extractor.py` | LLM that extracts one durable fact (or `NONE`) |
| `loop.py` | Agent loop with recall and save steps |
| `task_planner.py` | Decomposes the request, returns `NONE` when no tools are needed |
| `planner.py` | Chooses task and tool, aware of memories |
| `answer.py` | Final reply that can use memories |
| `state.py` | State plus `memories` and `add_memory()` |
| `runner.py` | Entry point, calls `create_database()` first |
| `executor.py`, `mcp_client.py`, `server.py` | Tool execution via MCP |
| `test_memory.py`, `test_memory_extractor.py`, `test_state.py`, `test_task_planner.py` | Manual tests |
| `memory.db` | Created at run time (SQLite file) |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Files `server.py`, `mcp_client.py`, `executor.py`, `test_state.py` and `test_task_planner.py` are unchanged from Days 8-10. New words today: **database** (a filing cabinet saved on disk), **SQL** (the language used to talk to it) and **JSON** (a way of writing a list of numbers as plain text). Everything is inside `agent/`.

**Big idea:** until now the agent forgot everything when the program closed. Now it keeps a **diary** in a file called `memory.db`. At the start of a request it **looks up** anything relevant from the past, and at the end it **writes down** what happened, plus any lasting fact about you.

Two kinds of memory are used:
- **Episodic**: a copy of the whole exchange ("you asked this, I replied that").
- **Semantic**: one short, lasting fact ("The user's name is Aziz").

### `memory.py`: the diary

**`create_database()`**: opens (or creates) the file `memory.db` and makes a table, a sheet with columns:

| Column | Holds |
|---|---|
| `id` | A number that counts up by itself |
| `user_message` | What you said (or the fact) |
| `assistant_message` | What the AI replied (empty for facts) |
| `embedding` | The meaning of the text as numbers, written as JSON text |
| `created_at` | The date and time, filled in automatically |

`CREATE TABLE IF NOT EXISTS` means "only if it is not there yet", so calling it on every run is safe. `connection.commit()` saves, `connection.close()` shuts the file.

**`create_embedding(text)`**: asks the `nomic-embed-text` AI to turn text into numbers that capture its meaning (same idea as Day 6).

**`cosine_similarity(v1, v2)`**: scores how close two lists of numbers are in meaning: 1 = same, 0 = unrelated (Day 6).

**`save_memory(user_message, assistant_message)`**

```python
text = user_message + "\n" + assistant_message
embedding = create_embedding(text)
cursor.execute("INSERT INTO memories (user_message, assistant_message, embedding) VALUES (?,?,?)",
               (user_message, assistant_message, json.dumps(embedding)))
```

Glue the question and the answer into one text, turn it into numbers, and **add a row**. The `?` marks are safe slots for the values (this stops a nasty trick called SQL injection). `json.dumps` turns the list of numbers into text so the database can store it.

**`search_semantic_memories(query, top_k=3, threshold=0.50)`**: the lookup.
1. Turn your new request into numbers.
2. Read **every** row from the table (`SELECT ... FROM memories`, `fetchall()`).
3. For each row, `json.loads` turns the text back into numbers and the job scores it against your request.
4. Keep rows scoring at or above **0.50** (`threshold`), sort them best first (`sort(..., reverse=True)`), and return at most 3 (`results[:top_k]` means "the first three").
5. This is why "What is my name?" finds "my name is Aziz": the **meaning** is close, even though the words differ.

**`save_semantic_memory(fact)`**: stores one fact as a row with an empty `assistant_message`.

> Known bug: this job calls `json.dump(embedding)` instead of `json.dumps(embedding)`, so saving a fact fails. See "Known issues" below.

### `memory_extractor.py`: deciding what is worth keeping

`extract_memory(user_message, assistant_message)` sends the exchange to the AI with a checklist. **Keep**: preferences, interests, goals, skills, projects, important facts. **Do not keep**: temporary questions, the current time, calculations, one-off requests, tool results, small talk. The AI replies with the single fact, or `NONE`. Without this filter the diary would fill with useless noise.

### `state.py`

Same notebook as Day 10, plus a `memories` list and `add_memory(state, memory)` to put each recalled memory in it.

### `task_planner.py`

Same as Day 10, plus **Critical Rules**: for greetings, personal introductions, questions about past chats ("what is my name?") and general knowledge ("explain gravity"), return **no tasks** (or `NONE`). Those need no helper; the agent can answer straight away.

### `planner.py`

Same two-line `TASK:` / `TOOL:` format as Day 10, but the prompt now also shows `Relevant Previous Memories`, and extra rules (9-12) say: use memories; if the request can be answered without a tool, or the task list is empty, reply just `FINISH`; never invent a tool name or write `TOOL: none`.

### `answer.py`

Same as Day 10, but the prompt now includes the recalled memories and tells the AI "use relevant previous memories when they help answer".

### `loop.py`: the loop with a diary

The same loop as Day 10, with three additions:

```python
memories = search_semantic_memories(user_request, top_k=3)
for memory in memories:
    add_memory(state, memory)
```
**Recall** at the very start: fetch the 3 closest memories and put them in the notebook.

```python
if decision.strip() == "FINISH":
    finish(state, format_answer(state))
    save_memory(user_request, format_answer(state))
    fact = extract_memory(user_request, format_answer)
    if fact != "NONE":
        save_semantic_memory(fact)
    break
```
**Save** when the planner says `FINISH`: write the answer, store the exchange in the diary, then ask the AI whether there is a lasting fact (`!=` means "is not equal to") and store it unless it said `NONE`.

> Known issues here: `format_answer(state)` is called twice (two AI calls and possibly two different answers), and `extract_memory` is given the **function** `format_answer` instead of the answer text. See "Known issues" below.

### `runner.py`

As on Day 10, plus a call to `create_database()` first, so the diary file exists before anything reads or writes it.

### Test scripts

- `test_memory.py`: creates the table, saves three memories (a name and two learning topics) and searches for "What is my name". Prints each match with its score.
- `test_memory_extractor.py`: gives the extractor a sentence about a learning goal and prints the fact it returns (it should not be `NONE`).

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Short-term memory** | `state` for one request (day 9) |
| **Long-term memory** | Facts saved in a database and kept between runs |
| **Embedding** | A vector of numbers that captures the meaning of text |
| **Cosine similarity** | Angle-based closeness of two vectors, used to rank memories |
| **Threshold and top_k** | Filter weak matches, then limit how many memories are used |
| **Memory extraction** | Let an LLM decide what is worth keeping, to avoid storing noise |
| **Parameterised SQL** | `?` placeholders prevent SQL injection |

## 4. Run it

```bash
cd 11_Memory/agent
python3 test_memory.py              # saves 3 memories, searches "What is my name"
python3 test_memory_extractor.py    # shows the extracted fact
python3 runner.py                   # try: "my name is Aziz", restart, then "what is my name?"
```
Requires the embedding model: `ollama pull nomic-embed-text` (served at the `BASE_URL` in `.env`).

## 5. Interview Q&A

**Q: Why embeddings instead of keyword search?**
They match meaning ("name" vs "called"), so retrieval still works when the words differ.

**Q: Why store a fact separately from the conversation?**
Whole conversations are noisy. A distilled fact is short, specific and retrieves cleanly.

**Q: Why a threshold?**
Without it the top-k always returns something, even if it is irrelevant, and that can mislead the model.

**Q: How would this scale?**
It scans every row, so cost grows linearly. At scale use a vector database (FAISS, Chroma, pgvector) or an index.

## 6. Known issues (found while documenting)
- `memory.save_semantic_memory` uses `json.dump(embedding)`, which crashes. It should be `json.dumps`.
- `loop.py` passes the function `format_answer` into `extract_memory` instead of the answer text, and calls `format_answer(state)` twice (two LLM calls).
- `memory_extractor`'s prompt never says "otherwise reply NONE", but `loop.py` relies on it.
- `memory.db` is tracked by git and holds personal data. Consider adding it to `.gitignore`.

## 7. Cheat sheet
```
recall:  search_semantic_memories(request) -> state["memories"]
act:     task_planner -> planner -> executor (loop)
save:    save_memory(request, answer) + extract_memory -> save_semantic_memory(fact)
Memory = text + embedding in SQLite; recall = cosine similarity above a threshold.
```
