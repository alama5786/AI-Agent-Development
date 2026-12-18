# Day 02: System Prompts and Role-Based Personas

**Theme:** control *how* the model behaves by choosing a **system prompt** (a persona) at startup.

## 1. Pitch

> "On day 2 I added role selection. The user picks a persona (teacher, Python expert, travel guide) and that choice becomes the `system` message at the start of the history, which steers every later reply."

## Explained Simply (for everyone, even kids)

**The idea:** you can ask the AI to **pretend to be someone**: a teacher, a Python expert or a travel guide. Same AI, different personality.

**How:** before the chat starts, the program whispers a secret instruction to the AI, like *"You are a friendly teacher."* The AI then talks that way for the whole chat.

**Everyday picture:** it is like an actor putting on a costume before a play.

```mermaid
flowchart LR
    A["🎭 Choose a costume: 1 teacher, 2 Python expert, 3 travel guide"] --> B["🤫 Program whispers the costume rule to the AI"]
    B --> C["🧑 You ask a question"]
    C --> D["🤖 AI answers in character"]
    D --> C
```

| Word | What it means |
|---|---|
| **Role / persona** | The character the AI plays |
| **System message** | The secret instruction that sets the character |

## Architecture and Workflow

### Architecture

```
                 start-up menu: 1 Teacher | 2 Python Expert | 3 Travel Guide
                                        │ user picks a number
                                        ▼
                         roles = { "1": prompt, "2": prompt, "3": prompt }
                                        │ roles.get(choice, default)
                                        ▼
┌────────┐        ┌───────────────────────────────────────────────┐        ┌──────────┐
│  USER  │ ─────► │ messages = [ {system: persona},               │ ─────► │   LLM    │
│        │ ◄───── │              {user}, {assistant}, {user} ... ]│ ◄───── │          │
└────────┘        └───────────────────────────────────────────────┘        └──────────┘
```

Same chat loop as day 1. The only new piece is the first message, with role `system`, which sets the persona.

### Workflow

```mermaid
flowchart TD
    A["Start"] --> B["Show role menu"]
    B --> C["User enters 1, 2 or 3"]
    C --> D["messages = system prompt from roles.get(choice, default)"]
    D --> E{"User input is exit or quit?"}
    E -- yes --> Z["Goodbye"]
    E -- no --> F["Append user message"]
    F --> G["Send whole messages list to LLM"]
    G --> H["Append and print assistant reply"]
    H --> I["Print conversation history for debugging"]
    I --> E
```

### Build it yourself (4 steps)

1. Start from the day 1 chat loop.
2. Create a `roles` dict that maps menu choices to system prompts.
3. Initialise `messages` with a single `{"role": "system", "content": roles.get(choice, fallback)}`.
4. Everything else is unchanged. Use `.get()` with a fallback so a bad menu choice still works.

```python
messages = [{"role": "system", "content": roles.get(choice, "You are a helpful assistant.")}]
```

## 2. Files

| File | Purpose |
|---|---|
| `assistant.py` | Chat assistant with a menu of roles and a visible conversation history |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` |

## 3. How it works

1. A `roles` dictionary maps `"1"`, `"2"`, `"3"` to system-prompt strings:
   - 1 → friendly school teacher (explain like to a 12-year-old)
   - 2 → Python expert (simple explanations)
   - 3 → travel guide (food, tips, transport)
2. The user types a number. `roles.get(choice, default)` picks the prompt, with a **safe default** if the input is invalid.
3. `messages` starts with `[{"role": "system", "content": <chosen prompt>}]`.
4. The same chat loop as day 1 runs. After each reply, it **prints the entire conversation history**, which is useful for seeing exactly what the model receives.

```
[system: persona] -> [user] -> [assistant] -> [user] -> [assistant] ...
        ^ always first, shapes every answer
```

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `import` brings in a tool box, `name = value` fills a labelled box, `name(...)` does a job.

The first part of `assistant.py` is the same as Day 1: read the private `.env` settings (`API_KEY`, `BASE_URL`, `MODEL`) and create `client`, the phone that calls the AI.

### The role menu

```python
roles = {
    "1": "you are a friendly school teacher, explain ... like to a 12 year old.",
    "2": "you are a python expert, ...",
    "3": "you are an experienced travel guide, ..."
}
```

`{ ... }` is a **labelled set**, like a menu board: a label on the left (`"1"`) and a value on the right (the instructions). `roles["2"]` would give the Python expert text. Each text tells the AI **who to be** and **how to answer**.

```python
print("1. Friendly School Teacher")
user_role = input("\nEnter the number corresponding to your desired role: ")
```

Show the menu, then wait for you to type a number into `user_role`.

### The secret first message

```python
messages = [
    {"role": "system",
     "content": roles.get(user_role, "You are a helpful assistant that ...")}
]
```

- A **system** message is a private instruction, like a director whispering to an actor before the play. The user never sees it, but the AI follows it in every answer.
- `roles.get(user_role, "...")` means "look up your choice on the menu; if it is not there (you typed 9), use this default text instead".

### The chat loop

```python
while True:
    user_input = input("\nYou: ")
    if user_input.lower() in ["exit", "quit"]: ... break
    messages.append({"role": "user", "content": user_input})
    response = client.chat.completions.create(model=os.getenv("MODEL"), messages=messages)
    ai_response = response.choices[0].message.content
    print("\nAI: " + ai_response)
    messages.append({"role": "assistant", "content": ai_response})
    for msg in messages:
        print(f"{msg['role'].capitalize()}: {msg['content']}")
```

- Same loop as Day 1: ask, remember, send the whole notebook, print, remember the reply.
- The last three lines are a **show-and-tell**: `for msg in messages:` does the step once for every message in the notebook, and prints `Role: text`. You can see exactly what the AI receives, including the hidden system message at the top.
- `f"..."` is text with holes `{ }` that are filled in with values.

**What changed from Day 1:** only the secret first message. The same AI becomes a teacher, an expert or a guide.

## 4. Key concepts

| Concept | Meaning |
|---|---|
| **System prompt** | Hidden instructions that set persona, tone and rules |
| **Prompt engineering** | Wording prompts to get the behaviour you want |
| **Dict lookup with default** | `dict.get(key, default)` avoids a crash on bad input |
| **Why print history?** | Shows that the "memory" is just a list of dicts |

## 5. Run it

```bash
cd 02_role_based_assistant
python3 assistant.py     # choose 1, 2 or 3, then chat; "exit" to quit
```

## 6. Interview Q&A

**Q: What is a system prompt and why is it useful?**
It is an instruction message the model treats as high-priority context. It sets role, style and constraints without the user repeating them.

**Q: Is a system prompt a security boundary?**
No. Users can sometimes override it with prompt injection. Never put secrets in it or rely on it alone for safety.

**Q: Same question, different roles. What changes?**
Only the first message in the list. The model, user message and API call are identical.

**Q: Where would you store the personas in a real app?**
In a config file or database, so they can be edited without code changes.

## 7. Limitations and next steps
- Typos in the role strings (e.g. "schjool") are cosmetic but would be visible to the model.
- The persona is fixed at startup, so there is no switching mid-chat.
- Printing the full history on every turn gets noisy.
- No tools yet, so the model can only talk (day 4 adds tools).
- Day 3 (`03_Prompt_Engineering`) extends this idea to five personas with richer prompt wording.

## 8. Cheat sheet
```
roles dict -> input() -> roles.get() -> messages[0] = system prompt -> normal chat loop
```
