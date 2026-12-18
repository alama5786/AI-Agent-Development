# Day 03: Prompt Engineering (Five Expert Assistants)

**Theme:** the model stays the same, and **the wording of the system prompt decides how it behaves**. Day 3 turns Day 2's "pick a costume" into "write good instructions" for five different assistants.

## 1. Pitch

> "On day 3 I focused on prompt engineering. The user picks one of five assistants (teacher, Python expert, travel guide, motivational coach, interviewer). Each is a carefully worded system prompt that sets the persona, the output style and a behaviour rule, for example 'ask one question at a time and give feedback after each answer'. The code barely changes, but the behaviour changes a lot."

## Explained Simply (for everyone, even kids)

**The idea:** the AI does exactly what its instructions say, so **better instructions give better answers**. Writing those instructions is called *prompt engineering*.

**How:** before the chat starts, you choose a helper. The program quietly gives the AI a short job description, such as *"You are a friendly school teacher. Use simple words and real-life examples."* Then the chat begins.

**Everyday picture:** hiring five different staff members with five different job descriptions. The building (the AI) is the same, but a teacher, a coach and an interviewer all behave differently because their job descriptions differ.

```mermaid
flowchart LR
    A["📋 Menu: 5 helpers"] --> B["✍️ Pick one job description"]
    B --> C["🤫 Program whispers it to the AI"]
    C --> D["🧑 You talk"]
    D --> E["🤖 AI answers in that style"]
    E --> D
```

| Word | What it means |
|---|---|
| **Prompt** | The instructions and questions we give the AI |
| **System prompt** | The secret job description given before the chat |
| **Prompt engineering** | Writing instructions so the AI behaves the way you want |
| **Persona** | The character or job the AI plays |

## Architecture and Workflow

### Architecture

```
             menu: 1 Teacher | 2 Python Expert | 3 Travel Guide | 4 Coach | 5 Interviewer
                                        │ user types a number
                                        ▼
                     roles = { "1": prompt, "2": prompt, ... "5": prompt }
                                        │ roles.get(choice, "You are a helpful AI assistant.")
                                        ▼
┌────────┐        ┌───────────────────────────────────────────────┐        ┌──────────┐
│  USER  │ ─────► │ messages = [ {system: persona},               │ ─────► │   LLM    │
│        │ ◄───── │              {user}, {assistant}, {user} ... ]│ ◄───── │          │
└────────┘        └───────────────────────────────────────────────┘        └──────────┘
```

### Workflow

```mermaid
flowchart TD
    A["Start: load .env, create client"] --> B["Print the 5-option menu"]
    B --> C["User enters 1 to 5"]
    C --> D["messages = system prompt from roles.get(choice, default)"]
    D --> E["Read user input"]
    E --> F["Append the user message"]
    F --> G{"Input is quit?"}
    G -- yes --> Z["Print goodbye and stop"]
    G -- no --> H["Send the whole messages list to the LLM"]
    H --> I["Print the reply"]
    I --> J["Append the reply to messages"]
    J --> E
```

### Build it yourself (4 steps)

1. Start from the Day 2 chat loop.
2. Write one system prompt per persona. Say **who** the model is, **how** it should answer (style, format) and **what rule** it must follow.
3. Put the chosen prompt first in `messages`, with `roles.get(choice, fallback)` so a bad choice still works.
4. Run each persona with the same question and compare the answers.

## 2. Files

| File | Purpose |
|---|---|
| `assistant.py` | Menu of five personas and a chat loop with memory |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` (private, not in git) |
| `.gitignore` | Keeps `.env` out of git |

## 3. How it works

1. `load_dotenv()` reads the settings, and `OpenAI(base_url=..., api_key=...)` creates the client. This is the same as Days 1 and 2.
2. The `roles` dictionary maps `"1"` to `"5"` to system prompts. Each one packs three things into a sentence:

| # | Persona | Who | Style or content rule |
|---|---|---|---|
| 1 | Teacher | friendly school teacher | simple language, real-life examples |
| 2 | Python Expert | senior Python developer | clear explanations, **always include Python examples** |
| 3 | Travel Guide | experienced travel guide | places, food, transportation, tips |
| 4 | Coach | motivational coach | encouraging, practical advice, positive attitude |
| 5 | Interviewer | professional interviewer | **one question at a time**, feedback after each answer |

3. The user types a number, and `roles.get(choice, "You are a helpful AI assistant.")` picks the prompt, with a safe default for any other input.
4. `messages` starts as `[{"role": "system", ...}]`.
5. The loop: read input, append it as `user`, stop on `quit`, send the full list to the model, print the reply, append it as `assistant`.

```
[system: persona] -> [user] -> [assistant] -> [user] -> [assistant] ...
        ^ always first, shapes every answer
```

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `import` brings in a tool box, `name = value` fills a labelled box, `name(...)` does a job.

### The setup

```python
from openai import OpenAI
from dotenv import load_dotenv
import os
load_dotenv()
client = OpenAI(base_url=os.getenv("BASE_URL"), api_key=os.getenv("API_KEY"))
```

Bring in the tools, read the private `.env` settings (address, password, model name), and create `client`, the phone that calls the AI.

### The banner and the job descriptions

```python
print("=" * 40)
print("      My AI Assistant")
```

`"=" * 40` repeats the `=` character 40 times, which draws a line.

```python
roles = {
    "1": "You are a friendly school teacher. ...",
    ...
    "5": "You are a professional interviewer. Ask one interview question at a time ..."
}
```

`{ ... }` is a **menu board**: a label on the left (`"1"`) and a value on the right (the job description). Each description does three jobs: it says **who** the AI is, how to **talk**, and what it must **do**. The interviewer is the most interesting: "one question at a time" and "give feedback after each answer" make the AI behave like a real conversation partner, and not dump ten questions at once.

### The menu and the choice

```python
print("1. Teacher") ... print("5. Interviewer")
choice = input("\nEnter your choice : ")
```

Show the five options, then pause and wait for you to type a number into the box `choice`.

### The secret first message

```python
messages = [
    {"role": "system",
     "content": roles.get(choice, "You are a helpful AI assistant.")}
]
```

- `messages` is the **notebook** of the conversation.
- A **system** message is a private instruction, like a director whispering to an actor. You never see it, but the AI follows it in every answer.
- `roles.get(choice, "...")` means "look up your choice on the menu board; if it isn't there (you typed 9), use this plain default instead".

### The chat loop

```python
while True:
    user_input = input("\nYou : ")
    messages.append({"role": "user", "content": user_input})
    if user_input.lower() == "quit":
        print("\nAI  : Goodbye! Have a great day.")
        break
    response = client.chat.completions.create(model=os.getenv("MODEL"), messages=messages)
    ai_reply = response.choices[0].message.content
    print("\nAI :", ai_reply)
    messages.append({"role": "assistant", "content": ai_reply})
```

- `while True:` means "keep repeating until told to stop".
- Each round: ask you for text, write it in the notebook, and check whether you typed `quit` (in any capitals). If so, say goodbye and `break` out of the loop.
- Otherwise, send the **whole notebook** to the AI (that is how it "remembers"), take the answer out of the reply (`choices[0].message.content`), print it, and write it into the notebook too.

## 4. Key concepts

| Concept | Meaning |
|---|---|
| **System prompt** | Hidden instructions that set persona, tone and rules |
| **Prompt engineering** | Designing the wording of prompts to get dependable behaviour |
| **Role + style + rule** | A good system prompt says who the model is, how it answers and what it must or must not do |
| **Behaviour rules** | Lines like "one question at a time" change the shape of the whole conversation |
| **Dict lookup with default** | `dict.get(key, default)` avoids a crash on a bad menu choice |
| **Chat memory** | The "memory" is just the `messages` list sent again on every turn |

## 5. Run it

```bash
cd 03_Prompt_Engineering
python3 assistant.py     # choose 1 to 5, then chat; type quit to stop
```

`.env` needs `BASE_URL`, `API_KEY` and `MODEL`. Try the same question ("What is a loop?") with options 1, 2 and 4, and compare.

## 6. Interview Q&A

**Q: What is prompt engineering?**
Writing and refining the instructions given to a model so that it behaves consistently. It includes the persona, the format, the constraints and sometimes examples.

**Q: What makes a good system prompt?**
It states the role, the audience, the style or output format, and any hard rules (for example "always include code examples"). Specific and short beats vague and long.

**Q: Why does the interviewer prompt say "one question at a time"?**
Without a rule like that the model tends to list many questions. A behaviour rule shapes the turn-by-turn flow, not only the tone.

**Q: What is the difference from Day 2?**
The code is nearly the same. Day 2 introduced the idea of a persona. Day 3 adds more personas with richer, rule-based wording, which is where the quality comes from.

**Q: Is a system prompt secure?**
No. Users can sometimes override it with prompt injection. Never put secrets in it.

## 7. Limitations and next steps

- The persona is fixed at startup, with no switching mid-chat.
- Only the exact word `quit` ends the chat (Day 2 also accepted `exit`). Capitals do not matter.
- The `quit` message is added to the history before the loop stops. It is harmless, since the program ends right after.
- Pressing Enter on an empty line sends an empty message to the model.
- There are no examples (few-shot) and no output-format requirements such as JSON. Those are the next prompt-engineering techniques to try.
- No error handling: a wrong key or an unreachable server crashes the script.
- The history grows forever, so a very long chat will eventually exceed the model's limit.
- There are no tools yet, so the model can only talk. Day 4 adds tools.

## 8. Cheat sheet

```
roles dict (5 prompts) -> input() -> roles.get(choice, default) -> messages[0] = system
-> loop: user -> LLM (whole history) -> assistant -> repeat until "quit"
```
