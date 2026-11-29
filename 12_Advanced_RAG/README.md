# Day 12: Advanced RAG (Chunking, Vector DB, Hybrid Search, Reranking)

**Theme:** upgrade the day 6 RAG. Instead of one embedding per whole file and a "best file" lookup, split the document into **chunks**, store them in a **vector database (ChromaDB)**, retrieve candidates with **hybrid scoring** (meaning + keywords), **rerank** them with an LLM, and answer from the best chunks only.

## 1. Pitch

> "On day 12 I built an advanced RAG pipeline. A document is split into overlapping 200-word chunks, each chunk is embedded with `nomic-embed-text` and stored in ChromaDB. For a question I fetch the nearest chunks, combine the vector similarity with a keyword-overlap score, then let an LLM rerank the candidates and keep the top three. Those chunks are the only context the generator is allowed to use, so answers are grounded and show their sources."

## Explained Simply (for everyone, even kids)

**The idea:** you have a **very long book** and a question. Reading the whole book every time is slow. So we cut the book into small pieces, find the pieces most likely to hold the answer, and let the AI read only those.

**How, in 5 easy steps:**
1. **Cut** the book into small pieces (with a little overlap, so no sentence is chopped in half).
2. **Label** each piece with a number code that describes its meaning, and **file** them in a smart cabinet (the vector database).
3. When you ask something, **find the closest pieces** from the cabinet.
4. **Double-check** them: score by meaning *and* by matching words, then ask the AI to grade the best ones, like a teacher marking homework.
5. The AI **writes the answer using only the best 3 pieces** and says where they came from.

**Everyday picture:** looking for a recipe in a thick cookbook. You flip to a few likely pages, a friend picks the best three, and you read only those.

```mermaid
flowchart TD
    A["📖 Long document"] --> B["✂️ Cut into small pieces"]
    B --> C["🔢 Give each piece a number code"]
    C --> D["🗄️ File them in the smart cabinet"]
    Q["🧑 You ask a question"] --> E["🔢 Turn the question into a code"]
    D --> F["🔍 Find the 5 closest pieces"]
    E --> F
    F --> G["⚖️ Score by meaning and matching words"]
    G --> H["🤖 AI grades them, keep the best 3"]
    H --> I["🤖 AI answers using ONLY those 3"]
    I --> J["🖥️ You read the answer and see the sources"]
```

| Word | What it means |
|---|---|
| **Chunk** | One small piece of the long document |
| **Embedding** | A number code for the meaning of a text |
| **Vector database** | A cabinet that finds the closest codes quickly |
| **Reranking** | A second, more careful grading of the best matches |
| **Hallucination** | When an AI makes things up; we avoid it by letting it read only the chosen pieces |

## Architecture and Workflow

### Architecture

```
┌──────────────────────────── INDEXING (once per run, build_rag) ─────────────────────────────┐
│ document/python.txt ─► chunker.create_chunks ─► embeddings.embed_chunks ─► chroma_store.add_chunks
│                        200 words, 50 overlap     vector per chunk            ChromaDB ./chroma_db
└──────────────────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────── QUERYING (every question, retrieve) ────────────────────────────┐
│ question ─► create_embedding ─► ChromaDB nearest 5 chunks        (stage A: vector search)    │
│                                      │                                                       │
│                                      ▼                                                       │
│              score = 0.7 x semantic + 0.3 x keyword_score        (stage B: hybrid scoring)   │
│                                      │                                                       │
│                                      ▼                                                       │
│              reranker.rerank: LLM gives each chunk 0-100         (stage C: rerank, keep 3)   │
│                                      │                                                       │
│                                      ▼                                                       │
│              generator.generate_answer: "use ONLY this context" ─► answer + sources          │
└──────────────────────────────────────────────────────────────────────────────────────────────┘

 Models (local Ollama):  nomic-embed-text = embeddings     qwen3:4b = reranker and answer writer
```

### Workflow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant M as main.py
    participant R as advanced_rag.py
    participant E as Embedding model
    participant C as ChromaDB
    participant L as Chat LLM
    M->>R: build_rag(text, python.txt)
    R->>R: create_chunks
    R->>E: embed every chunk
    R->>C: upsert chunks, vectors, metadata
    loop each question
        U->>M: question
        M->>R: retrieve(question, top_k 5)
        R->>E: embed question
        R->>C: query nearest 5
        R->>R: hybrid score = 0.7 semantic + 0.3 keyword
        R->>L: rerank: score each candidate 0 to 100
        L-->>R: scores, keep top 3
        R-->>M: top 3 chunks
        M->>L: generate_answer(question, chunks)
        L-->>M: grounded answer
        M-->>U: sources ranking and answer
    end
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Why each stage exists

| Stage | Problem it solves |
|---|---|
| **Chunking** | A whole document is too big for a precise vector and for the prompt |
| **Overlap** | A sentence cut at a boundary still appears whole in a neighbouring chunk |
| **Vector DB** | Fast nearest-neighbour search that persists on disk |
| **Hybrid scoring** | Embeddings capture meaning, keywords catch exact terms; together they are more robust |
| **Reranking** | A fast first pass is approximate; an LLM reading question and chunk together judges relevance better |
| **Grounded generation** | Forces the answer to come from retrieved text, which reduces hallucination |

### Build it yourself (7 steps)

1. `pip install openai chromadb numpy`, run Ollama, then `ollama pull nomic-embed-text` and `ollama pull qwen3:4b`.
2. `chunker.py`: split `text.split()` into windows of `chunk_size` words, stepping by `chunk_size - overlap`. Return dicts with `text`, `source`, `chunk_id`.
3. `embeddings.py`: `create_embedding(text)` calls the embeddings endpoint; `embed_chunks` adds an `embedding` key to each chunk.
4. `chroma_store.py`: `PersistentClient`, `get_or_create_collection`, `add_chunks` (use `upsert` with ids like `python.txt_3`) and `search` (`collection.query`).
5. `retriever.py`: write `keyword_score` (shared words divided by query words).
6. `reranker.py`: prompt the LLM with the question and one chunk, ask for "ONLY the number 0-100", parse it with `float()` and sort.
7. `advanced_rag.py` wires stages A, B and C; `generator.py` builds the "answer only from this context" prompt; `main.py` indexes once and loops over questions.

```python
# the heart of retrieve()
hits = chroma_search(create_embedding(query), top_k=5)            # A
for chunk in hits: chunk["score"] = 0.7*semantic + 0.3*keyword    # B
return rerank(query, sorted_candidates, top_k=3)                  # C
```

## 2. Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: indexes `document/python.txt`, then runs the question loop |
| `advanced_rag.py` | `build_rag()` for indexing and `retrieve()` for search, hybrid scoring and reranking |
| `chunker.py` | `create_chunks()`: overlapping word windows |
| `embeddings.py` | `create_embedding()` and `embed_chunks()` via Ollama |
| `chroma_store.py` | ChromaDB collection: `add_chunks()` and `search()` |
| `retriever.py` | `keyword_score()` (used) plus `cosine_similarity`, `semantic_search`, `hybrid_search` (in-memory versions, not used by the app) |
| `reranker.py` | `rerank()`: LLM relevance judge |
| `generator.py` | `generate_answer()`: final grounded answer |
| `document/python.txt` | The knowledge source |
| `chroma_db/` | Vector database files, created at run time (safe to delete; rebuilt on the next run) |

## 3. Key concepts

| Concept | Meaning |
|---|---|
| **Chunk** | A small passage of the document that is embedded and retrieved on its own |
| **Embedding** | Vector of numbers that represents meaning |
| **Vector database** | Stores vectors and finds the nearest ones quickly (ChromaDB) |
| **Distance vs similarity** | Chroma returns a distance (smaller is closer); `1 / (1 + distance)` turns it into a similarity |
| **Hybrid search** | Combine semantic and keyword scores with weights (0.7 / 0.3) |
| **Reranking** | Second pass that re-scores a small candidate list with a stronger model |
| **Grounding** | The prompt allows the model to use only the supplied context |
| **upsert** | Insert or update by id, so re-running does not duplicate chunks |

## 4. Run it

```bash
cd 12_Advanced_RAG
python3 main.py        # type a question, "exit" or "quit" to stop
```
Example questions: `what is python?`, `who created python?`, `what are python lists?`

Each question makes about 6 LLM calls (5 rerank scores plus the answer), so on a small local model it can take a while.

## 5. Interview Q&A

**Q: Why chunk instead of embedding the whole document?**
Smaller chunks give more precise vectors and let you send only the relevant passage to the LLM, which saves tokens and improves answers.

**Q: What is overlap for?**
So an idea that straddles a chunk boundary is not lost; it appears completely in at least one chunk.

**Q: Why combine keywords with embeddings?**
Embeddings can blur exact terms such as names or error codes, while keyword overlap rewards them. A weighted mix is more robust than either alone.

**Q: Why rerank if you already scored the chunks?**
First-stage scores come from independent vectors. A reranker reads the question and chunk together, so it judges relevance better, but it is slow, so it only runs on a handful of candidates.

**Q: How do you reduce hallucination?**
Restrict the prompt to retrieved context and tell the model to say when the answer is not present.

**Q: How would you measure quality?**
Build a small test set of questions with the expected chunk, then measure how often that chunk is in the retrieved top-k (hit rate or recall@k).

## 6. Known limitations
- `reranker.py` makes one LLM call per candidate, which is the slowest part. If the model prints reasoning (as `qwen3` can) before the number, `float()` fails and that chunk scores 0.
- `chroma_store.py` uses the relative path `./chroma_db`, so running from a different folder creates a second database.
- Only a single document is indexed, and every run re-embeds it (the `upsert` prevents duplicates but not the work).
- `retrieve()` prints candidate sources as a debug aid.
- `semantic_search()` and `hybrid_search()` in `retriever.py` are unused in the app.

## 7. Cheat sheet
```
build_rag : text -> chunks -> embeddings -> ChromaDB
retrieve  : question -> embed -> top 5 -> 0.7*semantic + 0.3*keyword -> LLM rerank -> top 3
generate  : top 3 chunks as context -> "answer only from context"
Day 6 = whole-file RAG.  Day 12 = chunks + vector DB + hybrid + rerank.
```
