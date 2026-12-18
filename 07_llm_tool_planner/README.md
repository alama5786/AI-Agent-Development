# Day 07: LLM-Based Tool Planner (the LLM Chooses the Tool)

**Theme:** replace brittle keyword routing with an **LLM planner** that reads the request and decides which tool to use.

## 1. Pitch

> "On day 7 I added a planner. A dedicated LLM call receives the user request plus a list of available tools and replies with just the tool name, or `none`. The assistant runs that tool, then makes a second LLM call to turn the raw tool result into a natural reply. This is the first real 'agentic' step: the model decides, the code executes."

## Explained Simply (for everyone, even kids)

**The idea:** in day 4 *we* wrote the rules about which helper to use ("if you see 'time'..."). Now we let the **AI decide** which helper to use. That is much smarter, because people say things in many ways ("what's the hour?", "got the time?").

**How:** the program asks the AI, *"Here are 3 helpers. Which fits this request?"* The AI names one. The program runs it, then asks the AI to explain the result in a friendly sentence.

**Everyday picture:** a manager (the AI) who reads your request and says "give this to the clock person", while the staff (our code) do the work.

```mermaid
flowchart TD
    A["🧑 You make a request"] --> B["🤖 AI manager: which helper fits?"]
    B --> C{"Chosen helper"}
    C --> D["🕒 Clock"]
    C --> E["🎲 Dice"]
    C --> F["🔑 Password"]
    D --> G["📦 Raw result"]
    E --> G
    F --> G
    G --> H["🤖 AI says it in friendly words"]
    H --> I["🖥️ You read it"]
```

| Word | What it means |
|---|---|
| **Planner** | The part that decides which helper to use |
| **Tool choice** | The helper the planner picked |

## Architecture and Workflow

### Architecture

```
                 ┌──────────────┐   1. "which tool?"   ┌───────────────────────┐
 user request ─► │ assistant.py │ ───────────────────► │ planner.choose_tool() │──► LLM call #1 (PLAN)
                 │ (orchestrator│ ◄─────────────────── │ returns a tool name   │
                 │              │   "roll_dice"        └───────────────────────┘
                 │              │   2. run it
                 │              │ ───────────────────► tools.py  get_current_time / roll_dice / generate_password
                 │              │ ◄─────────────────── raw result
                 │              │   3. phrase it
                 │              │ ───────────────────► LLM call #2 (RESPOND) ──► friendly reply to user
                 └──────────────┘
```

Two LLM calls per request. The model **decides**, our code **acts**. This split is the foundation of every agent.

### Workflow

```mermaid
flowchart TD
    A["User request"] --> B["choose_tool: LLM picks a tool name"]
    B --> C{"tool name"}
    C -- get_current_time --> D["get_current_time()"]
    C -- roll_dice --> E["roll_dice()"]
    C -- generate_password --> F["generate_password(12)"]
    C -- none or unknown --> G["result = sorry message"]
    D --> H["Build prompt: request + tool + result"]
    E --> H
    F --> H
    G --> H
    H --> I["LLM writes the final reply"]
    I --> J["Print reply"]
```

### Build it yourself (4 steps)

1. Reuse `tools.py` from day 5.
2. In `planner.py` write a prompt that lists each tool with a one-line description and says "reply with the tool name only, or none".
3. `choose_tool()` returns `response...content.strip().lower()` so the reply is easy to compare.
4. In `assistant.py`, map the name to a function with `if/elif`, then make a second LLM call that turns the raw result into a sentence.

## 2. Files

| File | Purpose |
|---|---|
| `planner.py` | `choose_tool(user_request)`: asks the LLM to pick a tool name |
| `assistant.py` | Main app: plan, execute, respond |
| `tools.py` | `get_current_time`, `roll_dice`, `generate_password` (plus `read_text_file`, unused here) |
| `test_planner.py` | Checks that the planner picks the right tool for three sample requests |
| `test_tool.py` | Calls each tool directly |

## 3. Flow

```
user input
   │
   ▼
choose_tool()  ── LLM call #1 (planner) ──►  "get_current_time" | "roll_dice" | "generate_password" | "none"
   │
   ▼
if/elif dispatch in assistant.py  -> run the matching Python function
   │ (none -> "I'm sorry, I cannot assist with that request.")
   ▼
LLM call #2: prompt = user request + tool chosen + tool result
   │
   ▼
natural-language answer printed
```

### `planner.py` in detail
- The prompt lists each tool with a one-line description.
- It instructs: "respond with the tool name only, or `none`".
- The reply is `.strip().lower()`-ed so it compares cleanly with the tool names.

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. `tools.py` and `test_tool.py` are unchanged from Days 4-5: they hold the three helpers (time, dice, password) and a manual check.

**Big idea:** on Day 4 a **fixed word list** chose the helper. Now the **AI chooses**. Our code only does the work and the AI does the deciding and the friendly wording.

### `planner.py`: ask the AI which helper to use

```python
def choose_tool(user_request):
   planner_prompt = f"""
You are an AI assistant.
Available tools:
1. get_current_time: Returns the current time.
2. roll_dice: Rolls a dice and returns the result.
3. generate_password: Generates a random password of specified length.
if no tool is suitable for the user's request, respond with 'none'.
...
User request: {user_request}
Please respond with the tool name only ... or 'none' ...
"""
    response = client.chat.completions.create(model=os.getenv("MODEL"), messages=[...])
    tool_choice = response.choices[0].message.content.strip().lower()
    return tool_choice
```

- The job takes your sentence and builds a **menu card** for the AI: the helpers it may pick, what each does, and "answer with the name only". Forcing a one-word answer makes the reply easy to check.
- `f"""..."""` is a long piece of text with a hole `{user_request}` filled in with your sentence.
- `.strip().lower()` tidies the reply: removes stray spaces and capitals, so ` Roll_Dice ` becomes `roll_dice`. The job returns that name.
- The extra message `"your are an AI planner"` is the secret system instruction. The role is written in capitals (`"SYSTEM"`), which some servers accept and others may not.

### `test_planner.py`

Asks three sample requests ("What is the current time?", "Roll a dice for me.", "Generate a random password.") and prints which helper the AI chose. It needs the AI running.

### `assistant.py`: plan, act, respond

```python
tool = choose_tool(user_input)

if tool == "get_current_time":
    result = get_current_time()
elif tool == "roll_dice":
    result = roll_dice()
elif tool == "generate_password":
    length = 12
    result = generate_password(length)
else:
    result = "I'm sorry, I cannot assist with that request."
```

- **Plan:** the AI names a helper. **Act:** `if / elif / else` is a chain of questions (is it this? else is it that? ...) and the first match runs the real helper. `==` means "is equal to". The password length is fixed at 12 here.

```python
prompt = f"""You are an AI assistant.
User request: {user_input}
Tool chosen: {tool}
Tool result: {result}
Please provide a response to the user based on the tool result and the user request.
"""
response = client.chat.completions.create(...)
print("\nAI: " + response.choices[0].message.content.strip())
```

- **Respond:** a **second** call gives the AI the question, the chosen helper and the raw result, and asks it to write a friendly reply. So "roll a dice" becomes "You rolled a 4!" instead of a bare `4`.
- This chat has **no memory**: each turn is sent on its own.
- The exit check, `client` and loop are the same as Day 1.

## 4. Key concepts

| Concept | Meaning |
|---|---|
| **Planner / router** | A component (here an LLM call) that decides *what to do next* |
| **Tool description** | The text the LLM uses to pick a tool, so it must be clear |
| **Two-call pattern** | Call 1 chooses the action. Call 2 turns the result into a human answer |
| **Constrained output** | Telling the model to answer with one word makes parsing easy |
| **Fallback (`none`)** | Always give the model a "no tool fits" option |

## 5. Run it

```bash
cd 07_llm_tool_planner
python3 test_planner.py     # prints the chosen tool for 3 requests
python3 assistant.py        # try: "roll a dice", "what time is it", "make me a password"
```

## 6. Interview Q&A

**Q: Why use an LLM to pick tools instead of `if "time" in text`?**
It understands intent and phrasing ("what's the hour?"), and it scales to many tools without writing rules for each.

**Q: What can go wrong?**
The model may add extra words (`Tool: roll_dice`), pick a non-existent tool, or hallucinate. Mitigations: validate against a whitelist, retry, use JSON or native function calling, and use `temperature=0`.

**Q: Why is there a `none` option?**
Without it, the model is forced to pick a tool even for unrelated requests.

**Q: Why a second LLM call?**
Raw tool output ("4") isn't a friendly answer. The second call phrases it in context.

**Q: Cost of this design?**
Two LLM calls per request, so more latency and tokens.

## 7. Known issues
- `planner.py` sends `"role": "SYSTEM"` in uppercase. The standard role is lowercase `system`, and some servers reject it.
- `generate_password` uses a hard-coded length of 12, because the planner doesn't extract arguments.
- No whitelist validation. An unexpected planner reply silently falls into the "cannot assist" branch.
- No conversation memory in `assistant.py` (each request is independent).
- Tool metadata is duplicated in the prompt text and in the if/elif chain. Adding a tool means editing both.

## 8. Cheat sheet
```
choose_tool(request) -> tool name -> run function -> LLM turns result into a reply
Planner = decide.  Code = execute.  LLM again = explain.
```
