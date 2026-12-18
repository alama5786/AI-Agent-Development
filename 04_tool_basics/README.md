# Day 04: Tools (Giving the Assistant "Hands")

**Theme:** let the assistant do things an LLM can't do alone (get the real time, roll a dice, generate a secure password) by running ordinary Python functions.

## 1. Pitch

> "On day 4 I introduced tools. I wrote plain Python functions and a small `tool_manager` that routes the user's input to the right function using keyword matching. This is the simplest form of tool use, and it sets up the later LLM-driven planner."

## Explained Simply (for everyone, even kids)

**The idea:** the AI can only *talk*. It cannot check a clock or roll a dice. So we give our program **little helpers (tools)** that can.

**How:** when you type something, the program first looks for magic words. If you say "time", the *clock helper* answers. If you say "dice", the *dice helper* answers. If there is no magic word, the question goes to the AI as normal chat.

**Everyday picture:** a receptionist at a desk. If you ask the time, she looks at the clock. For anything else she passes you to the expert.

```mermaid
flowchart TD
    A["🧑 You type something"] --> B{"🔍 Magic word?"}
    B -- "time" --> C["🕒 Clock helper"]
    B -- "dice" --> D["🎲 Dice helper"]
    B -- "password" --> E["🔑 Password helper"]
    B -- "no magic word" --> F["🤖 Ask the AI"]
    C --> G["🖥️ Show answer"]
    D --> G
    E --> G
    F --> G
```

| Word | What it means |
|---|---|
| **Tool** | A small helper function that does one job |
| **Keyword** | A magic word the program looks for |

## Architecture and Workflow

### Architecture

```
┌────────┐   input    ┌──────────────┐ keyword hit ┌───────────────┐   calls   ┌───────────────────┐
│  USER  │ ─────────► │ assistant.py │ ──────────► │ tool_manager  │ ────────► │ tools.py          │
│        │ ◄───────── │ (chat loop)  │ ◄────────── │ execute_tool()│ ◄──────── │ get_current_time  │
└────────┘   answer   └──────┬───────┘   result    └───────────────┘  value    │ roll_dice         │
                             │ no keyword matched (None)                       │ generate_password │
                             ▼                                                 └───────────────────┘
                        ┌─────────┐
                        │   LLM   │  normal chat with history
                        └─────────┘
```

Layers: **UI** (`assistant.py`) → **router** (`tool_manager.py`) → **tools** (`tools.py`). Each layer only knows the one below it.

### Workflow

```mermaid
flowchart TD
    A["User types a message"] --> B["execute_tool(user_input)"]
    B --> C{"Contains time, dice or password?"}
    C -- time --> T1["get_current_time()"]
    C -- dice --> T2["roll_dice()"]
    C -- password --> T3["ask for length, then generate_password(n)"]
    C -- none --> L["Send to LLM as normal chat"]
    T1 --> R["Print tool result"]
    T2 --> R
    T3 --> R
    L --> P["Print LLM reply"]
    R --> A
    P --> A
```

### Build it yourself (4 steps)

1. Write plain functions in `tools.py` (`get_current_time`, `roll_dice`, `generate_password`). Test each with `test_tool.py` before touching the LLM.
2. Write `execute_tool(text)` in `tool_manager.py`: keyword check, call the function, return a string, else `None`.
3. In the chat loop, call `execute_tool` first. If it returns a value, print it and `continue`.
4. Otherwise fall through to the normal LLM call.

```python
result = execute_tool(user_input)
if result:
    print(result); continue
# ...otherwise call the LLM
```

## 2. Files

| File | Purpose |
|---|---|
| `tools.py` | The actual tool functions |
| `tool_manager.py` | `execute_tool(user_input)`: decides which tool (if any) to run |
| `assistant.py` | The chat app. It checks for a tool first and only then talks to the LLM |
| `test_tool.py` | Calls each tool directly to verify it works |
| `test_tool_manager.py` | Tests the routing with sample inputs, including an unknown command |

## 3. The tools (`tools.py`)

| Function | Behaviour |
|---|---|
| `get_current_time()` | Returns `dd-mm-YYYY hh:mm:ss AM/PM` using `datetime.now()` |
| `roll_dice(sides=6)` | `random.randint(1, sides)` |
| `generate_password(length=12)` | Picks `length` characters from letters, digits and punctuation using `secrets.choice` (cryptographically secure, unlike `random`) |

## 4. Flow

```
user input
   │
   ▼
execute_tool(user_input)       <- keyword routing
   ├─ contains "time"     -> get_current_time()
   ├─ contains "dice"     -> roll_dice()
   ├─ contains "password" -> asks for length -> generate_password(n)
   └─ otherwise           -> None  (so the assistant would talk to the LLM)
```

`assistant.py` calls `execute_tool` first. If a result comes back, it prints it and skips the LLM.

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def name():` teaches the computer a new job, `return` hands back its answer, `import` brings in a tool box.

### `tools.py`: three small helpers

```python
def get_current_time():
    return datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
```
- A job with no inputs. `datetime.now()` asks the computer's clock for the time; `strftime(...)` writes it in a chosen style: day-month-year, hours:minutes:seconds, and AM/PM. `return` gives the text back.
- **Why a tool?** An AI has no clock. It cannot know the time by itself.

```python
def roll_dice(sides=6):
    return random.randint(1, sides)
```
- `sides=6` means "a dice with 6 faces, unless told otherwise". `randint(1, sides)` picks a whole number from 1 up to `sides`.

```python
def generate_password(length=12):
    charecters = (string.ascii_letters + string.digits + string.punctuation)
    password = ""
    for _ in range(length):
        password += secrets.choice(charecters)
    return password
```
- `charecters` is the **bag of allowed symbols**: letters, digits and punctuation, joined with `+`. (The spelling mistake is in the code, but it works.)
- `password = ""` starts with an empty piece of text.
- `for _ in range(length):` repeats the step `length` times (12 by default). The `_` means "I do not care about the count".
- Each time, `secrets.choice(...)` pulls one random symbol from the bag and `+=` sticks it on the end. `secrets` is a **safe** random picker made for passwords, harder to guess than normal `random`.

### `tool_manager.py`: the receptionist

```python
def execute_tool(user_input):
    if "time" in user_input.lower():
        return f"Current Time: {get_current_time()}"
    elif "dice" in user_input.lower():
        return f"Rolling a 6-sided dice: {roll_dice()}"
    elif "password" in user_input.lower():
        length = input("Enter the desired password length: ")
        if length.isdigit():
            return f"... {generate_password(int(length))}"
        else:
            return "Please enter a valid number for the password length."
    else:
        return None
```

- It reads your sentence and looks for a **keyword**: `if "time" in ...` asks "does the word *time* appear anywhere in what you typed?". `.lower()` ignores capital letters.
- `if / elif / else` is a chain of questions: first this, otherwise that, otherwise the last choice. The first one that is true wins.
- For `password` it needs a number, so it **asks you** with `input(...)`. `isdigit()` checks that you typed only digits (so "abc" is refused politely) and `int(...)` turns the text "16" into the number 16.
- If nothing matches, `return None` means "I have nothing to say", so the caller hands the message to the AI.

### `assistant.py`: the chat with helpers

The setup is the same as Day 2 (the persona menu and the secret system message). What is new is inside the loop:

```python
tool_result = execute_tool(user_input)
if tool_result:
    print("\n AI: " + tool_result)
    continue
```

Before bothering the AI, ask the receptionist. If it gave an answer, show it and `continue` (skip the rest and go back to the top of the loop). Otherwise the message goes to the AI exactly as on Day 2.

> Known bug in the file: the line `break` after the exit message sits at the wrong indentation, so the loop ends on the first message it reaches. See "Known issues" below.

### `test_tool.py` and `test_tool_manager.py`: quick checks

Two tiny scripts you run by hand. They call the helpers directly and print what comes back, so you can see they work **without** the AI. In `test_tool_manager.py` the last line, "unknown command", should print `None`.

## 5. Key concepts

| Concept | Meaning |
|---|---|
| **Tool / function** | A normal function the program can run on request |
| **Routing** | Choosing which tool fits a request. Here it is rule-based (`if "time" in text`) |
| **`secrets` vs `random`** | `secrets` is for security-sensitive values like passwords and tokens |
| **Separation of concerns** | Tools in one file, routing in another, UI in a third |
| **Test scripts** | Small scripts that run each piece in isolation |

## 6. Run it

```bash
cd 04_tool_basics
python3 test_tool.py
python3 test_tool_manager.py
python3 assistant.py
```

## 7. Interview Q&A

**Q: Why can't the LLM just tell me the time?**
It has no live data. A tool fetches facts from the real world and the app passes them in.

**Q: Weakness of keyword routing?**
It is brittle. "What time does the shop open?" triggers the time tool, and "sometimes" contains "time". That is why day 7 lets the LLM choose the tool.

**Q: Why `secrets` for passwords?**
`random` is predictable (a pseudo-random generator). `secrets` uses the OS's secure randomness.

**Q: Why write `test_*.py` files?**
To check each layer independently before wiring it into the app, which makes debugging much easier.

## 8. Known issues in this folder (good "what I'd fix" answers)
- In `assistant.py` the `break` after the exit check is **not indented under the `if`**. Any input that isn't a tool command ends the loop before reaching the LLM. It should sit inside `if user_input.lower() in ["exit","quit"]:`.
- `tool_manager.execute_tool` calls `input()` itself (for the password length), mixing UI with logic.
- The dice always has 6 sides in the router, even though `roll_dice` supports `sides`.
- The tool check happens *before* the exit check.

## 9. Cheat sheet
```
tools.py        -> real functions (time, dice, password)
tool_manager.py -> keyword router, returns text or None
assistant.py    -> try tool first, else LLM
```
