# Day 05: Working with Files (Summarize and Ask Questions About a Document)

**Theme:** give the assistant a **file-reading tool** and use it for two document tasks: summarising and question answering (grounded in the file text).

## 1. Pitch

> "On day 5 I added a `read_text_file` tool. With the commands `summarize <file>` and `ask <file> <question>`, the assistant loads a document from `data/`, puts its text into the prompt, and asks the LLM to summarise it or answer strictly from it. This is manual context injection, the idea that RAG automates on day 6."

## Explained Simply (for everyone, even kids)

**The idea:** the AI can **read a file you give it** and then either shorten it or answer questions about it.

**How:** you type `summarize notes.txt`. The program opens the file, pastes the whole text next to your request and sends both to the AI. For questions, it adds a rule: *"Only use this file. If the answer isn't there, say so."*

**Everyday picture:** handing a student a page and saying, "Tell me the short version," or "Answer this, but only from this page."

```mermaid
flowchart TD
    A["🧑 You type a command"] --> B{"Which command?"}
    B -- "summarize file" --> C["📄 Open the file"]
    B -- "ask file question" --> D["📄 Open the file"]
    C --> E["🤖 AI: write a short summary"]
    D --> F["🤖 AI: answer ONLY from this file"]
    E --> G["🖥️ Show result"]
    F --> G
```

| Word | What it means |
|---|---|
| **Summary** | A short version of a long text |
| **Grounded answer** | An answer that sticks to the given file instead of guessing |

## Architecture and Workflow

### Architecture

```
                        ┌───────────────────── assistant.py ─────────────────────┐
 user command ────────► │  command router (checks the start of the text)          │
                        │   "summarize <file>"   "ask <file> <question>"   other  │
                        └───────┬─────────────────────┬──────────────────────┬────┘
                                │                     │                      │
                                ▼                     ▼                      ▼
                        read_text_file()      read_text_file()        execute_tool()
                        data/<file>           data/<file>             or normal chat
                                │                     │
                                ▼                     ▼
                      prompt: "Summarize"     prompt: "Answer ONLY from the document"
                                └──────────┬──────────┘
                                           ▼
                                          LLM ──► printed answer
```

The whole file goes **inside the prompt**. This is the idea RAG (day 6) improves on by sending only the relevant document.

### Workflow

```mermaid
flowchart TD
    A["User input"] --> B{"Starts with summarize?"}
    B -- yes --> C["read data/file"] --> D["Prompt: Summarize the document"] --> L["LLM"]
    B -- no --> E{"Starts with ask?"}
    E -- yes --> F["split into file and question"] --> G["read data/file"] --> H["Prompt: answer only from document, else say not present"] --> L
    E -- no --> I{"Keyword tool matches?"}
    I -- yes --> J["Print tool result"]
    I -- no --> K["Normal chat with history"] --> L
    L --> M["Print answer"]
```

### Build it yourself (4 steps)

1. Add `read_text_file(path)` to `tools.py`. Return error text instead of raising, so the chat keeps running.
2. For `summarize`, strip the command word, read the file and build `f"Summarize the following document:\n\n{content}"`.
3. For `ask`, use `user_input.split(maxsplit=2)` to get `[command, filename, question]`.
4. Write a grounded prompt that says "answer only from the document, otherwise say it is not present". This is what reduces hallucination.

## 2. Files

| File | Purpose |
|---|---|
| `tools.py` | Day 4 tools plus the new `read_text_file(file_path)` |
| `tool_manager.py` | Keyword router (time / dice / password), unchanged from day 4 |
| `assistant.py` | Chat app, now with `summarize` and `ask` commands |
| `data/notes.txt` | Sample doc about Python |
| `data/project.txt` | Sample doc about a "Smart Library System" project |
| `test_tool.py`, `test_tool_manager.py`, `test_tool_file.py` | Test scripts for tools, routing and the file reader |

## 3. New tool: `read_text_file`

```python
with open(file_path, 'r') as f: return f.read()
```
It returns friendly error strings instead of crashing on `FileNotFoundError` or other exceptions.

## 4. Command flow

```
summarize notes.txt
   -> read data/notes.txt
   -> prompt: "Summarize the following document: <text>"
   -> LLM -> print

ask project.txt Who is on the team?
   -> split into [ "ask", "project.txt", "Who is on the team?" ]   (split(maxsplit=2))
   -> read data/project.txt
   -> prompt: "Answer ONLY from the document; else say the answer is not present"
   -> LLM -> print
```

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Files that are unchanged from earlier days (`tool_manager.py`, the three helpers in `tools.py`, the two test scripts) are explained in the Day 4 README: they check your words for *time*, *dice* or *password* and run the matching helper.

### New helper in `tools.py`: `read_text_file`

```python
def read_text_file(file_path):
    try:
        with open(file_path, 'r') as file:
            return file.read()
    except FileNotFoundError:
        return f"Error: The file '{file_path}' was not found."
    except Exception as e:
        return f"An error occurred while reading the file: {e}"
```

- It opens a text file and gives back everything written in it.
- `try: ... except ...` means "**try** this; if something goes wrong, do the `except` part instead of crashing". Two kinds of trouble are handled: the file does not exist (`FileNotFoundError`), or anything else (`Exception`).
- `with open(file_path, 'r') as file:` opens the file for reading (`'r'`) and closes it again automatically. `file.read()` returns all of its text.
- The errors are returned as **normal sentences**, not crashes, so the chat keeps running and shows you the problem.

### `test_tool_file.py`

Reads `data/notes.txt` using a full address on the computer and prints it. If your project lives somewhere else, change the address.

### `assistant.py`: two new commands

The setup (role menu, secret system message, `client`) is the same as Days 2 and 4. New code lives in the loop.

**Command 1: `summarize notes.txt`**

```python
text = user_input.lower()
if text.startswith("summarize "):
    filename = user_input[len("summarize "):].strip()
    file_content = read_text_file("data/" + filename)
    prompt = f"Summarize the following document:\n\n{file_content}"
    response = client.chat.completions.create(model=os.getenv("MODEL"), messages=[{"role": "user", "content": prompt}])
    print("\nAI: " + response.choices[0].message.content)
    continue
```

- `startswith("summarize ")` asks "does the line begin with this word?".
- `user_input[len("summarize "):]` **cuts off** the first 10 letters, keeping only the file name. `.strip()` removes spaces at the ends.
- The file is read from the `data` folder, **pasted into a message** after the words "Summarize the following document:", and sent to the AI. The AI never opens files itself; the program reads the file and hands over the text.
- `continue` means "done with this turn, go back and wait for the next question".

**Command 2: `ask notes.txt what is the deadline?`**

```python
parts = user_input.split(maxsplit=2)
filename = parts[1].strip()
question = parts[2].strip()
```

- `split(maxsplit=2)` cuts the sentence at spaces, but **at most two cuts**, giving three pieces: the word `ask`, the file name, and the whole rest of the sentence as the question. Pieces are numbered from 0, so `parts[1]` is the file and `parts[2]` the question. (`print(parts)` is a leftover debug line.)
- The prompt then says: "here is a document and a question; answer from the document; if the answer is not in it, say so". This rule is what stops the AI from **making things up**.

**The order of checks in the loop:** summarize, then ask, then the keyword tools, then the exit words, then a normal chat. The first one that applies handles the message.

> Known bug in the file: the `break` after the goodbye message is at the wrong indentation, so a normal chat message ends the loop. See "Known issues" below.

## 5. Key concepts

| Concept | Meaning |
|---|---|
| **Context injection** | Paste the relevant text into the prompt so the model can use it |
| **Grounded answering** | Instruct the model to answer only from the supplied text and to admit when it isn't there, which reduces hallucination |
| **`str.split(maxsplit=2)`** | Splits on the first two spaces only, so the question keeps its spaces |
| **Command parsing** | Using `startswith("summarize ")` and `startswith("ask ")` as simple commands |
| **Graceful errors** | Return an error message instead of letting the program crash |

## 6. Run it

```bash
cd 05_file_summarizer_qa                      # run from here, because the code reads "data/<file>"
python3 test_tool_file.py
python3 assistant.py
#   summarize notes.txt
#   ask project.txt What database does the project use?
```

## 7. Interview Q&A

**Q: Why tell the model to answer only from the document?**
It limits hallucination and makes answers verifiable against the source.

**Q: What breaks when the file is huge?**
It won't fit in the context window and costs more. Solutions: chunking and retrieval (day 6).

**Q: Why return error strings from the tool?**
So the app keeps running and the user sees what went wrong.

**Q: Why `maxsplit=2`?**
To separate the command and filename from the free-text question.

## 8. Known issues
- Same unindented `break` bug as day 4's `assistant.py`: normal chat messages end the loop without reaching the LLM.
- `ask file` with no question raises `IndexError`, because there is no validation of `parts`.
- The file path is hard-coded relative to `data/`, so the script must be run from `05_file_summarizer_qa/`.
- No path sanitising, so `summarize ../../secret.txt` could read outside `data/` (path traversal).
- Whole files are sent every time, with no chunking.

## 9. Cheat sheet
```
read_text_file -> put text in prompt -> "answer only from this" -> LLM
Two commands: summarize <file>, ask <file> <question>
```
