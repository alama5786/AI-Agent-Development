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
