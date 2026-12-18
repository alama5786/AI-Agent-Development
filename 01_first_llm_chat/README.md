# Day 01: First LLM Call and a Chat Assistant

**Theme:** talk to an LLM from Python, then turn the one-shot call into a multi-turn chat that remembers the conversation.

## 1. Pitch

> "On day 1 I connected Python to an LLM through the OpenAI-compatible API, loading config from `.env`. I then built a terminal chat assistant that keeps the full message history, so the model remembers earlier turns."

## Explained Simply (for everyone, even kids)

**The idea:** an AI is like a very smart friend who lives inside the computer. You write to it, and it writes back.

**The catch:** this friend has **no memory**. Every time you speak, it forgets everything. So before each new question, our program hands the friend the **whole diary of the chat so far**. That is how it seems to remember.

**Everyday picture:** imagine talking to someone through a mail slot. Every time, you slide in the full conversation on paper, and they write the next line.

```mermaid
flowchart LR
    A["🧑 You type a message"] --> B["📒 Program adds it to the chat diary"]
    B --> C["🤖 Program sends the WHOLE diary to the AI"]
    C --> D["💬 AI writes a reply"]
    D --> E["📒 Program adds the reply to the diary"]
    E --> F["🖥️ You read the reply"]
    F --> A
```

| Word | What it means |
|---|---|
| **AI / LLM** | A computer program that has read a huge amount of text and can write replies |
| **Message** | One line of the conversation |
| **`.env` file** | A small private note holding the secret password and address of the AI |

## Architecture and Workflow

### Architecture

```
┌──────────────┐   text    ┌──────────────────────────────┐   HTTPS    ┌─────────────────────┐
│     USER     │ ────────► │  assistant.py (Python app)   │ ─────────► │  LLM server         │
│  (terminal)  │ ◄──────── │                              │ ◄───────── │  (Ollama / OpenAI)  │
└──────────────┘   reply   │  messages = [ ... history ]  │  messages  │  /chat/completions  │
                           └──────────────┬───────────────┘   + reply  └─────────────────────┘
                                          │ reads once at start
                                          ▼
                                   .env  (BASE_URL, API_KEY, MODEL)
```

The only moving part is a Python **list** (`messages`). The model is stateless, so the app owns the memory.

### Workflow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as assistant.py
    participant L as LLM
    A->>A: load_dotenv and create client
    loop every turn until exit or quit
        U->>A: types a message
        A->>A: messages.append(role user)
        A->>L: chat.completions.create(model, messages)
        L-->>A: assistant reply
        A->>A: messages.append(role assistant)
        A-->>U: print reply
    end
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Build it yourself (5 steps)

1. `pip install openai python-dotenv`, then create `.env` with `BASE_URL`, `API_KEY`, `MODEL`.
2. `load_dotenv()` and create `client = OpenAI(api_key=..., base_url=...)`.
3. Make one call with `messages=[{"role": "user", "content": "hi"}]` and print `response.choices[0].message.content` (this is `hello_ai.py`).
4. Wrap it in `while True`, keeping a `messages` list.
5. After each reply, append it as `{"role": "assistant", ...}` so the next call includes it.

```python
messages = []
while True:
    messages.append({"role": "user", "content": input("You: ")})
    reply = client.chat.completions.create(model=MODEL, messages=messages)
    text = reply.choices[0].message.content
    messages.append({"role": "assistant", "content": text})
    print(text)
```

## 2. Files

| File | Purpose |
|---|---|
| `hello_ai.py` | The smallest possible LLM call: one question in, one answer printed |
| `assistant.py` | Interactive chatbot with conversation memory |
| `.env` | `BASE_URL`, `API_KEY`, `MODEL` (kept out of the code) |

## 3. How it works

### `hello_ai.py`
1. `load_dotenv()` reads `.env` into environment variables.
2. `OpenAI(api_key=..., base_url=...)` creates the client. A custom `base_url` lets the **same library talk to any OpenAI-compatible server** (here, a local Ollama).
3. `client.chat.completions.create(model, messages)` sends the request.
4. `response.choices[0].message.content` is the model's text.

### `assistant.py`
```
messages = []                      # memory
loop:
    read user input
    exit/quit? -> stop
    messages.append({"role": "user", ...})
    response = LLM(messages)       # send the WHOLE history
    messages.append({"role": "assistant", ...})
    print reply
```

## Code explained in plain words (no Python knowledge needed)

> New to code? The table "Reading the code with no Python knowledge" in the main `README.md` explains words like `import`, `def` and `=`. Short version: `import` brings in a ready-made tool box, `name = value` puts something in a labelled box, `name(...)` does a job, and `#` lines are notes for humans.

**Both files start the same way:**

```python
from openai import OpenAI
from dotenv import load_dotenv
import os
load_dotenv()
client = OpenAI(api_key=os.getenv("API_KEY"), base_url=os.getenv("BASE_URL"))
```

- Bring in three tool boxes: `OpenAI` (a phone to call an AI), `load_dotenv` (reads a private settings file called `.env`) and `os` (lets the program look at the computer's settings).
- `load_dotenv()` reads `.env`, which holds three secrets: `API_KEY` (a password), `BASE_URL` (the AI's address) and `MODEL` (which AI to talk to). Secrets live there so they are never written in the code.
- `client = OpenAI(...)` dials the AI's address with the password and keeps the phone in a box called `client`.

### `hello_ai.py`: ask one question

```python
response = client.chat.completions.create(
    model=os.getenv("MODEL"),
    messages=[{"role": "user", "content": "explain python to 12 year old"}]
)
print(response.choices[0].message.content)
```

- `create(...)` sends a message to the AI and waits for the reply.
- `messages=[ ... ]` is a list of everything said so far. Here it holds one message: `role` is **who** spoke (`user` = you) and `content` is **what** was said.
- The reply comes back in a package. `response.choices[0].message.content` opens the package: take the first choice (`[0]`, computers count from zero), then its message, then its text.
- `print` shows the text on screen. The AI is asked once and forgets everything afterwards.

### `assistant.py`: a chat that remembers

```python
messages = []
while True:
    user_input = input("\nYou: ")
    if user_input.lower() in ["exit", "quit"]:
        print("Exiting the AI Assistant. Goodbye!")
        break
    messages.append({"role": "user", "content": user_input})
    response = client.chat.completions.create(model=os.getenv("MODEL"), messages=messages)
    ai_response = response.choices[0].message.content
    messages.append({"role": "assistant", "content": ai_response})
    print("\nAI: " + ai_response)
```

- `messages = []` starts with an **empty notebook** of the conversation.
- `while True:` means "repeat the indented steps forever", until something says `break` (stop).
- `input("You: ")` shows a prompt and waits for you to type; your words go in `user_input`.
- `.lower()` turns your text into small letters, so `EXIT`, `Exit` and `exit` all work. `in ["exit", "quit"]` asks "is it one of these two words?". If yes, say goodbye and `break` out of the loop.
- `messages.append(...)` writes your message at the end of the notebook. The **whole notebook** is sent to the AI every time. That is the only reason it remembers: the AI itself forgets everything between calls.
- The AI's reply is written into the notebook too (with `role: assistant`), so the next turn can see it. Then it is printed.

## 4. Key concepts

| Concept | Meaning |
|---|---|
| **Chat Completions API** | Send a list of messages, get the next assistant message |
| **Roles** | `system` (rules), `user` (human), `assistant` (model) |
| **Stateless model** | The model remembers nothing. *You* resend history every call, and that is what "memory" means |
| **`.env` + `python-dotenv`** | Keeps secrets and settings out of source code |
| **OpenAI-compatible endpoint** | Swap providers (Ollama, OpenAI, etc.) by changing `BASE_URL` and `MODEL` only |
| **Context window** | History grows each turn, so cost and latency grow, and eventually it overflows |

## 5. Run it

```bash
cd 01_first_llm_chat
python3 hello_ai.py
python3 assistant.py        # type "exit" or "quit" to stop
```

## 6. Interview Q&A

**Q: Does an LLM remember previous messages?**
No. It is stateless. The app stores messages in a list and resends them each call.

**Q: Why use `base_url`?**
To point the OpenAI SDK at a different, compatible server such as local Ollama, with no code change.

**Q: What happens if the conversation gets very long?**
It eventually exceeds the context window and cost grows. Fix: truncate old messages, summarise them, or use retrieval.

**Q: Why keep the API key in `.env`?**
To avoid hard-coding secrets and committing them to git.

## 7. Limitations and next steps
- No system prompt, so the model has no persona (day 2 fixes this).
- History grows without bound.
- No error handling for network or API failures.
- **Security note:** `.env` is tracked by git in this repo and there is no `.gitignore`. Add a `.gitignore` with `.env` and rotate any real keys.

## 8. Cheat sheet
```
.env -> load_dotenv -> OpenAI(client) -> chat.completions.create(messages) -> choices[0].message.content
Memory = a Python list you resend every time.
```
