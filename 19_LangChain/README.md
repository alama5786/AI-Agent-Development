# Day 19: LangChain (Model, Prompts, Tools, MCP, RAG and an Agent)

**Theme:** the pieces built by hand on earlier days (LLM call, prompt, tools, MCP, RAG, memory, agent) are rebuilt with **LangChain**, a framework that provides them as ready-made, composable components. The day ends with one agent that combines **MCP tools** and a **knowledge-base search tool** backed by a FAISS vector store. Everything runs locally on Ollama.

## 1. Pitch

> "On day 19 I rebuilt my agent stack with LangChain. A `ChatOllama` model is shared by every script. A `ChatPromptTemplate` holds the prompt, and the `@tool` decorator turns Python functions into tools. A RAG pipeline loads `notes.txt`, splits it with `RecursiveCharacterTextSplitter`, embeds the chunks with `nomic-embed-text` and stores them in FAISS, and `as_retriever()` gives a retriever. A chain `{context, question} | prompt | model | StrOutputParser()` answers from retrieved context only. `MultiServerMCPClient` loads tools from my FastMCP server over stdio. Finally `create_agent` gets the MCP tools plus a `search_knowledge` tool built on the retriever, and decides by itself which one to call. I also showed that a model has no memory unless you pass the message history back in."

## Explained Simply (for everyone, even kids)

**The idea:** earlier days built every part of the helper robot with your own hands. Day 19 is a **box of ready-made Lego parts** (LangChain). You snap the parts together instead of cutting each one yourself:
- a **brain** (the model),
- a **question form** with blanks to fill in (the prompt),
- **little helpers** (tools: clock, dice, password maker),
- a **notebook with an index** (the retriever over `notes.txt`),
- a **helper shop** next door (the MCP server).

The final agent is a robot that, given a question, picks the right part: "ask the clock", "roll the dice" or "look in my notebook".

```mermaid
flowchart TD
    A["🧑 You ask a question"] --> B["🤖 Agent (create_agent)"]
    B --> C{"Which helper do I need?"}
    C -- "time, dice, password" --> D["🔌 MCP shop (server.py)"]
    C -- "facts from my notes" --> E["📓 search_knowledge (retriever)"]
    E --> F["🗂️ FAISS index of notes.txt chunks"]
    D --> G["Result goes back to the agent"]
    F --> G
    G --> H["💬 Agent writes the final answer"]
```

| Word | What it means |
|---|---|
| **Chat model** | The LLM wrapped as a LangChain object (`ChatOllama`) |
| **Prompt template** | A message with blanks like `{question}` that are filled in later |
| **Chain** | Parts joined with `\|`; the output of one is the input of the next |
| **Tool** | A Python function the model may ask to run (`@tool`) |
| **Retriever** | Given a question, returns the most similar chunks of text |
| **Vector store (FAISS)** | A fast index of embeddings, searched by meaning |
| **MCP adapter** | Turns tools on an MCP server into LangChain tools |
| **Agent** | A model that loops: think, call a tool, read the result, answer |

## Architecture and Workflow

### Complete architecture

```
                     YOU:  python final_agent.py
                                  │ "According to my notes, what is MCP?"
                                  ▼
┌──────────────────────────── final_agent.py ───────────────────────────────────┐
│ mcp_tools = await client.get_tools()          tools from the MCP server        │
│ tools = mcp_tools + [search_knowledge]                                         │
│ agent = create_agent(model=model, tools=tools)                                 │
│ result = await agent.ainvoke({"messages": [...]})  ──► print last message      │
└───────┬─────────────────────────┬────────────────────────────┬────────────────┘
        ▼                         ▼                            ▼
┌─── model.py ──────┐  ┌──── mcp_tools.py ───────────┐  ┌──── retriever.py ───────────────────┐
│ ChatOllama        │  │ MultiServerMCPClient        │  │ TextLoader("notes.txt")             │
│  model="qwen3:4b" │  │  time_server: stdio         │  │ RecursiveCharacterTextSplitter      │
└───────────────────┘  │  command: python server.py  │  │   chunk_size=300, overlap=50        │
                       └──────────────┬──────────────┘  │ OllamaEmbeddings(nomic-embed-text)  │
                                      ▼                 │ FAISS.from_documents(chunks, emb)   │
                       ┌──────── server.py ──────────┐  │ retriever = vector_store.as_retriever()
                       │ FastMCP "Time Server"       │  └─────────────────────────────────────┘
                       │ current_time, roll_dice,    │
                       │ generate_password           │
                       └─────────────────────────────┘
```

### Workflow of the final agent

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as Agent (final_agent.py)
    participant L as ChatOllama
    participant R as Retriever (FAISS)
    participant M as MCP server
    U->>A: "According to my notes, what is MCP?"
    A->>M: client.get_tools()
    M-->>A: current_time, roll_dice, generate_password
    A->>L: messages + tool list (3 MCP tools + search_knowledge)
    L-->>A: tool call: search_knowledge("What is MCP?")
    A->>R: retriever.invoke(question)
    R-->>A: top matching chunks of notes.txt
    A->>L: messages + tool result
    L-->>A: final answer grounded in the notes
    A-->>U: FINAL ANSWER
```

> The numbers on the arrows show the order. For a question like "What is the current time?" (`main.py`) the model calls an MCP tool instead and the retriever is never used.

### The scripts, from simple to complete

| Step | Script | What it shows |
|---|---|---|
| 1 | `memory_demo.py` | Two separate `invoke` calls: the model forgets the name |
| 2 | `memory_with_history.py` | Passing the earlier messages back in gives it "memory" |
| 3 | `prompt.py` | `ChatPromptTemplate` with a system message and `{question}` |
| 4 | `tools.py` + `test_tool.py` | `@tool` functions, called with `.invoke({})` |
| 5 | `retriever.py` + `test_retriever.py` | Load, split, embed, index, retrieve |
| 6 | `rag.py` | A full RAG chain: retriever, prompt, model, parser |
| 7 | `server.py` + `mcp_tools.py` + `main.py` | Agent using MCP tools only |
| 8 | `final_agent.py` | Agent using MCP tools and the knowledge search |

### Build it yourself (8 steps)

1. Install: `pip install langchain langchain-ollama langchain-community langchain-text-splitters langchain-mcp-adapters faiss-cpu fastmcp`, then `ollama pull qwen3:4b` and `ollama pull nomic-embed-text`.
2. `model.py`: `ChatOllama(model="qwen3:4b")`. Call it with `model.invoke(...)`.
3. Show memory: a second call forgets, so keep a `messages` list and append each reply.
4. `prompt.py` with `ChatPromptTemplate.from_messages`; `tools.py` with `@tool` functions.
5. `retriever.py`: `TextLoader`, splitter, `OllamaEmbeddings`, `FAISS.from_documents`, `as_retriever()`.
6. `rag.py`: build the chain `{"context": get_context, "question": ...} | prompt | model | StrOutputParser()`.
7. `server.py` (FastMCP) and `mcp_tools.py` (`MultiServerMCPClient` with a stdio config); `main.py` passes the tools to `create_agent`.
8. `final_agent.py`: wrap the retriever in a `@tool`, add it to the MCP tools and run the agent.

```python
@tool
def search_knowledge(question: str) -> str:
    """Search the local knowledge base and return relevant information."""
    documents = retriever.invoke(question)
    return "\n\n".join(d.page_content for d in documents)

agent = create_agent(model=model, tools=mcp_tools + [search_knowledge])
result = await agent.ainvoke({"messages": [{"role": "user", "content": "..."}]})
```

## 2. Files

| File | Purpose |
|---|---|
| `model.py` | Shared `ChatOllama` model (`qwen3:4b`) |
| `prompt.py` | `ChatPromptTemplate` example |
| `memory_demo.py` | Shows the model has no memory between calls |
| `memory_with_history.py` | Shows memory by passing the message history |
| `tools.py` | Local LangChain tools: `current_time`, `roll_dice`, `generate_password` |
| `test_tool.py` | Calls a local tool directly |
| `notes.txt` | The knowledge base (MCP and LangChain facts) |
| `retriever.py` | Builds the FAISS vector store and exposes `retriever` |
| `test_retriever.py` | Prints the chunks retrieved for "What is MCP?" |
| `rag.py` | RAG chain that answers only from retrieved context |
| `server.py` | FastMCP server with the same three tools |
| `mcp_tools.py` | `MultiServerMCPClient` pointing at `server.py` over stdio |
| `main.py` | Agent with MCP tools only ("What is the current time?") |
| `final_agent.py` | Agent with MCP tools and `search_knowledge` |

## 2b. The code explained line by line (no Python knowledge needed)

**Five things to know before reading any code:**

| You will see | Plain meaning |
|---|---|
| `import X` / `from X import Y` | "Bring in a ready-made tool box (or one tool from it) that someone else wrote." Like taking a hammer out of a shed. |
| `name = something` | "Put `something` in a labelled box called `name`." The box can be used later. |
| `name(...)` | "Do the job called `name`, using what is in the brackets." The brackets hold the instructions for the job. |
| `def name():` | "Here is a new job I am teaching the computer, called `name`." The indented lines under it are the steps. |
| `"text in quotes"` | Plain words, not instructions. |

Also: a line starting with `@` (like `@tool`) is a **sticker** put on the job right below it, changing how it is treated. `return` means "hand back this answer". `#` or text inside `""" """` right under a job's name is just a note for humans (and, here, also read by the AI).

---

### `model.py`: choose the brain

```python
from langchain_ollama import ChatOllama

model = ChatOllama(model="qwen3:4b")
```

- Line 1: bring in `ChatOllama`, a connector to **Ollama**, the program that runs an AI on your own computer.
- Line 3: create the connector, tell it to use the AI named `qwen3:4b`, and keep it in a box called `model`.
- Every other file says `from model import model` to borrow this same brain. Change the name here and everything changes.

### `memory_demo.py`: the AI forgets

```python
response = model.invoke("My name is Aziz.")
print(response.content)
response = model.invoke("What is my name?")
print(response.content)
```

- `invoke` means "send this message to the AI and wait for the reply".
- `response.content` is the text of the reply; `print` shows it on screen.
- The second question is sent **alone**, so the AI has no idea who "my" is. It will usually say it does not know. **Lesson: the AI has no memory by itself.**

### `memory_with_history.py`: giving it a memory

```python
messages = [ {"role": "user", "content": "My name is Aziz."} ]
first_response = model.invoke(messages)
messages.append({"role": "assistant", "content": first_response.content})
messages.append({"role": "user", "content": "What is my name?"})
second_response = model.invoke(messages)
print(second_response.content)
```

- `messages = [ ... ]` is a **list**: a numbered row of items. Each item is a message with a `role` (who spoke: `user` = you, `assistant` = the AI) and `content` (what was said).
- After the first reply, `append` **adds** the AI's answer to the end of the list, then adds your new question.
- The whole list is sent again, so the AI can read the conversation so far and answer "Aziz". **Lesson: memory = re-sending the earlier conversation.**

### `prompt.py`: a question form with blanks

```python
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an AI agent engineering teacher."),
    ("human", "{question}")
])
```

- A **prompt template** is a letter with a blank. `system` is a secret instruction telling the AI who to be (a teacher). `human` is the user's message, and `{question}` is the blank that gets filled in each time.
- It is only a form; nothing is sent to the AI until another file uses it.

### `tools.py`: little helpers the AI may use

```python
@tool
def current_time() -> str:
    """Return the current date and time."""
    from datetime import datetime
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")
```

- `@tool` is the sticker meaning "the AI is allowed to ask for this job to be run".
- `def current_time()` teaches the job. `-> str` says the answer is text.
- The words in `""" """` are the job's **label**. The AI reads the label to decide when the job is useful, so it must be clear.
- `datetime.now()` asks the computer for the time, and `strftime(...)` writes it as `day-month-year hours:minutes:seconds`.
- `roll_dice` picks a whole number from 1 to 6 with `random.randint(1, 6)`.
- `generate_password(length=12)` makes a password. `length: int = 12` means "a whole number; use 12 if nobody says". It builds a menu of allowed characters (letters, digits, symbols) and picks one at random, `length` times, using `secrets.choice`, a **safe** random picker meant for passwords. `"".join(...)` glues the picks into one piece of text.

### `test_tool.py`: try a helper by hand

```python
from tools import current_time
result = current_time.invoke({})
print(result)
```

Borrow the `current_time` job from `tools.py`, run it directly (`{}` means "no extra information needed") and print the answer. No AI is involved. It proves the helper works.

### `notes.txt`: the notebook

Plain text with facts about **MCP** and **LangChain**. It is not code. It is the "book" that the retriever reads.

### `retriever.py`: build the searchable notebook

```python
loader = TextLoader("notes.txt", encoding="utf-8")
documents = loader.load()

splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
chunks = splitter.split_documents(documents)

embeddings = OllamaEmbeddings(model="nomic-embed-text")

vector_store = FAISS.from_documents(chunks, embeddings)
retriever = vector_store.as_retriever()
```

Six steps, like making an index for a book:
1. **Load**: open `notes.txt` and read its text (`utf-8` is just the way letters are stored).
2. **Split**: cut the text into small pieces called **chunks** of about 300 letters. `chunk_overlap=50` makes neighbouring pieces share 50 letters so a sentence is not sliced in half.
3. **Embeddings**: choose a second AI (`nomic-embed-text`) that turns a piece of text into a **list of numbers describing its meaning**. Texts with similar meaning get similar numbers.
4. **Store**: `FAISS` is a very fast filing cabinet for those number lists. `from_documents` feeds in every chunk and files it.
5. **Retriever**: `as_retriever()` makes a search window on the cabinet: give it a question and it returns the chunks whose meaning is closest.

Note that this runs as soon as another file imports it, so the notes are re-indexed every time.

### `test_retriever.py`: try the search

```python
results = retriever.invoke("What is MCP?")
for document in results:
    print("\n--- DOCUMENT ---")
    print(document.page_content)
```

Ask the search window "What is MCP?". `for document in results:` means "do the indented steps once for each found piece". Each piece is printed under a heading, so you see which parts of the notes were found.

### `rag.py`: answer using only the notebook

**RAG** = Retrieval-Augmented Generation = "look it up first, then answer".

```python
prompt = ChatPromptTemplate.from_template("""
Answer the question using only the provided context.
Context: {context}
Question: {question}
""")

def get_context(question):
    documents = retriever.invoke(question)
    return "\n\n".join(document.page_content for document in documents)

chain = ({"context": get_context, "question": lambda x: x}
         | prompt | model | StrOutputParser())

answer = chain.invoke("What is MCP?")
print(answer)
```

- The **prompt** has two blanks, `{context}` (the found notes) and `{question}`, plus the rule "use only the notes".
- `get_context` is a job: search for the question, then glue the text of the found chunks together with blank lines between them.
- `chain` is an **assembly line**. The `|` sign means "pass the result to the next station":
  1. fill both blanks (`get_context` makes the notes, `lambda x: x` simply passes the question along unchanged),
  2. put them into the prompt,
  3. send it to the AI (`model`),
  4. `StrOutputParser()` pulls out just the answer text.
- `chain.invoke("What is MCP?")` runs the line and `print` shows the answer.

### `server.py`: a shop of helpers (MCP server)

```python
mcp = FastMCP("Time Server")

@mcp.tool()
def current_time(): ...
@mcp.tool()
def roll_dice(): ...
@mcp.tool()
def generate_password(length: int = 12): ...

if __name__ == "__main__":
    print("Starting MCP server..")
    mcp.run()
```

- `FastMCP("Time Server")` opens a **shop** named "Time Server". **MCP** is a standard way for a program to list and use another program's helpers.
- `@mcp.tool()` puts each of the three jobs (the same ones as in `tools.py`) on the shop's shelf.
- The last two lines mean: "only when this file is started directly, print a message and open the shop for customers".

### `mcp_tools.py`: the address of the shop

```python
client = MultiServerMCPClient({
    "time_server": {
        "transport": "stdio",
        "command": "python",
        "args": ["server.py"]
    }
})
```

This is the customer's address book. It says: "there is a shop called `time_server`; to open it, run the command `python server.py`, and talk to it through the program's text input and output (`stdio`)". "Multi" means more shops can be added to the book.

### `main.py`: an agent that uses the shop

```python
async def main():
    tools = await client.get_tools()
    agent = create_agent(model=model, tools=tools)
    result = await agent.ainvoke({"messages": [{"role": "user", "content": "What is the current time?"}]})
    print("\nFINAL ANSWER")
    print(result["messages"][-1].content)

if __name__ == "__main__":
    asyncio.run(main())
```

- `async` / `await` / `asyncio.run`: the program may have to **wait** for the shop to answer, and these words let it wait politely instead of freezing. Read `await` as "wait here for the reply".
- `client.get_tools()`: visit the shop and ask what is on the shelf.
- `create_agent(model=..., tools=...)`: build an **agent**, an AI that is given a set of helpers and decides on its own whether to use one.
- `ainvoke(...)` hands the agent your question: "What is the current time?". The agent asks the shop for `current_time`, reads the result and writes the answer.
- `result["messages"][-1]` means "the last message in the conversation", which is the final answer. `.content` is its text.
- The last two lines mean "when this file is started directly, run `main`".

### `final_agent.py`: shop helpers plus the notebook

```python
@tool
def search_knowledge(question: str) -> str:
    """Search the local knowledge base and return relevant information."""
    documents = retriever.invoke(question)
    return "\n\n".join(document.page_content for document in documents)
```

This is the key idea of the day: the **notebook search from `retriever.py` is turned into a helper** with the `@tool` sticker. Its label tells the AI "use me to look things up in my notes".

```python
mcp_tools = await client.get_tools()
tools = mcp_tools + [search_knowledge]
agent = create_agent(model=model, tools=tools)
```

Collect the shop's three helpers, add the notebook helper to the same list (`+` joins two lists), and give the agent all four. For "According to my notes, what is MCP?", the agent picks `search_knowledge`, reads the found chunks and answers from them. For "roll a dice" it would pick the shop's `roll_dice` instead. The rest of the file is the same as `main.py`.

---

### How the files depend on each other

```
model.py ◄── memory_demo.py, memory_with_history.py, rag.py, main.py, final_agent.py
notes.txt ──► retriever.py ◄── test_retriever.py, rag.py, final_agent.py
server.py ◄── mcp_tools.py ◄── main.py, final_agent.py
tools.py  ◄── test_tool.py            prompt.py (standalone example)
```

An arrow means "is used by". The files at the left are building blocks; `final_agent.py` at the end uses almost all of them.

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Runnable / `invoke`** | Models, prompts, retrievers and tools all share the same `invoke` call |
| **LCEL pipe `\|`** | Chains parts so each output feeds the next |
| **`@tool` decorator** | Builds a tool schema from the function signature and docstring |
| **Docstring matters** | The model reads it to decide when to use the tool |
| **Chunking** | 300-character chunks with 50 overlap so facts are not cut in half |
| **Embeddings + FAISS** | Chunks become vectors; search finds the closest by meaning |
| **MCP adapters** | `get_tools()` is async and returns tools usable by any LangChain agent |
| **`create_agent`** | Ready-made tool-calling agent loop |
| **Retriever as a tool** | RAG becomes optional: the agent searches only when it needs to |

## 4. Run it

```bash
source .venv/bin/activate           # from the repo root
cd 19_LangChain
ollama pull qwen3:4b
ollama pull nomic-embed-text
python test_retriever.py            # check retrieval first
python rag.py                       # RAG chain
python main.py                      # agent with MCP tools
python final_agent.py               # agent with MCP tools and notes search
```

Run the scripts from inside `19_LangChain`: `notes.txt` and `server.py` are opened by relative path.

## 5. Interview Q&A

**Q: Why use LangChain instead of calling the model directly?**
It gives standard interfaces for models, prompts, tools, retrievers and agents, so parts can be swapped (for example Ollama for another provider) without rewriting the agent.

**Q: Does the model remember earlier messages?**
No. Each `invoke` is independent. Memory means sending the earlier messages again, as `memory_with_history.py` does.

**Q: How does the agent know when to search the notes?**
`search_knowledge` has a name and docstring that the model sees with the other tools. It chooses the tool whose description matches the question.

**Q: Why is the retriever wrapped as a tool instead of always being called?**
Then questions like "roll a dice" skip retrieval, which saves time and keeps irrelevant text out of the prompt.

**Q: What does `MultiServerMCPClient` do?**
It starts or connects to MCP servers (here, `server.py` over stdio), discovers their tools and converts them into LangChain tools.

**Q: What are the weaknesses?**
A small local model may skip tools, the index is rebuilt on every run, and `retriever.py` runs at import time so any script that imports it re-embeds `notes.txt`.

## 6. Known limitations
- The FAISS index is built in memory on every import of `retriever.py`; it is not saved to disk.
- `mcp_tools.py` starts the server with `"command": "python"`, so the right virtual environment must be active.
- `server.py` and `tools.py` duplicate the same three tools (one as MCP, one as local LangChain tools).
- `notes.txt` is tiny, so retrieval quality is not really tested.
- The retriever returns the default number of chunks (4) with no score threshold.
- `qwen3:4b` is small and sometimes ignores tools or answers from its own knowledge.
- `rag.py` runs its example question at import time, so it is a script, not a module.

## 7. Cheat sheet
```
model     = ChatOllama(model="qwen3:4b")
chain     = {"context": get_context, "question": ...} | prompt | model | StrOutputParser()
retriever = FAISS.from_documents(chunks, OllamaEmbeddings(...)).as_retriever()
tools     = await MultiServerMCPClient({...}).get_tools() + [search_knowledge]
agent     = create_agent(model=model, tools=tools);  await agent.ainvoke({"messages": [...]})
Day 9 = hand-made loop.  Day 16 = LangGraph.  Day 19 = LangChain components and create_agent.
```
