# Day 06: RAG (Retrieval-Augmented Generation) with Embeddings

**Theme:** instead of the user naming a file, the system **finds the most relevant document automatically** using embeddings and cosine similarity, then answers from it.

## 1. Pitch

> "On day 6 I built a basic RAG pipeline. Each document in `knowledge/` is converted to an embedding vector with `nomic-embed-text` (via Ollama). At question time I embed the question, compute cosine similarity against every document, pick the best match, and put that document into the prompt so the LLM answers using only that context."

## Explained Simply (for everyone, even kids)

**The idea:** imagine a library with many books. When you ask a question, you do not want to hand the AI every book. We find the **one best book** first, then let the AI read just that.

**How does the computer know which book fits?** It turns every book (and your question) into a secret **number code that describes the meaning**. Books and questions about similar things get similar codes. The program picks the book whose code is closest to your question's code.

**Everyday picture:** a librarian who knows what every book is about, points you to the right one, and then a friend reads it and answers.

```mermaid
flowchart TD
    A["📚 Before chatting: give every book a number code"] --> B["🧑 You ask a question"]
    B --> C["🔢 Turn the question into a number code"]
    C --> D["🔍 Compare with every book's code"]
    D --> E["📖 Pick the closest book"]
    E --> F["🤖 AI reads ONLY that book and answers"]
    F --> G["🖥️ You get the answer"]
```

| Word | What it means |
|---|---|
| **RAG** | "Look it up first, then answer" |
| **Embedding** | A number code that stands for the meaning of a text |
| **Similarity** | How close two codes are, so how close two meanings are |

## Architecture and Workflow

### Architecture

```
┌─────────────────────────── INDEXING (once at start-up) ───────────────────────────┐
│ knowledge/*.txt ─► load_document() ─► {filename: text} ─► create_embedding() ─┐     │
│                                                                                ▼    │
│                                                        document_embeddings {filename: vector}
└─────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────── QUERYING (every question) ─────────────────────────────┐
│ question ─► create_embedding() ─► cosine_similarity vs every document vector         │
│                                              │ pick highest score                    │
│                                              ▼                                       │
│                                    best document text                                │
│                                              │                                       │
│              prompt = "Answer only using: <document>  Question: <q>"                 │
│                                              ▼                                       │
│                                       Chat LLM (.env) ─► answer                      │
└─────────────────────────────────────────────────────────────────────────────────────┘

 Two models:  embedding model = nomic-embed-text on local Ollama (text -> numbers)
              chat model      = whatever .env points to (numbers are never shown to it)
```

### Workflow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant R as rag.py
    participant E as Embedding model
    participant L as Chat LLM
    Note over R,E: start-up
    R->>R: load_document(knowledge)
    loop each document
        R->>E: create_embedding(text)
        E-->>R: vector
    end
    loop each question
        U->>R: question
        R->>E: create_embedding(question)
        E-->>R: question vector
        R->>R: cosine_similarity with every document, keep best
        R->>L: prompt containing best document and the question
        L-->>R: answer
        R-->>U: print answer
    end
```

> The numbers on the arrows show the order in which things happen: 1 happens first, then 2, then 3, and so on.

### Build it yourself (5 steps)

1. Run Ollama and `ollama pull nomic-embed-text`. Point an `OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")` client at it.
2. Write `create_embedding(text)` that returns `client.embeddings.create(model=..., input=[text]).data[0].embedding`.
3. Write `cosine_similarity(a, b)` with NumPy: `dot(a, b) / (norm(a) * norm(b))`.
4. At start-up embed every document once and keep a dict `{filename: vector}`.
5. For each question: embed it, loop over the dict, keep the highest score, then paste that document into the prompt.

```python
best = max(doc_vectors, key=lambda name: cosine_similarity(q_vec, doc_vectors[name]))
prompt = f"Answer using only this content: {documents[best]}\nQuestion: {question}"
```

## 2. Files

| File | Purpose |
|---|---|
| `rag.py` | **Main app** for this day: the full RAG chat loop |
| `retriever.py` | `load_document()` reads all `knowledge/*.txt` into a dict. `retrieve(question)` is a naive substring-search baseline |
| `similarity.py` | `cosine_similarity(vec1, vec2)` using NumPy |
| `test_embedding.py` | Defines `create_embedding(text)` and also runs a demo comparing two sentences |
| `test_retriever.py` | Tries the baseline `retrieve("weather")` |
| `knowledge/*.txt` | The knowledge base: `machinelearning`, `mysql`, `python`, `weather` |

## 3. The RAG pipeline

```
 INDEXING (once at startup)                 QUERYING (every question)
 ───────────────────────────                ─────────────────────────────
 knowledge/*.txt                            user question
      │ load_document()                          │ create_embedding()
      ▼                                          ▼
 {filename: text}                           question vector
      │ create_embedding()                       │
      ▼                                          ▼ cosine_similarity vs each doc
 {filename: vector}  ───────────────────►   best-scoring document
                                                 │
                                                 ▼
                              prompt = "Answer using only this content: <doc> Question: <q>"
                                                 │
                                                 ▼
                                                LLM -> answer
```

## 4. Key ideas explained simply

- **Embedding:** a list of numbers (768 for `nomic-embed-text`) that captures a text's *meaning*. Similar meaning leads to vectors pointing in similar directions.
- **Cosine similarity:** `dot(a, b) / (|a| * |b|)`. It ranges from -1 to 1, and closer to 1 means more similar. It compares direction, not length. The code returns 0 if either vector has zero length, to avoid dividing by zero.
- **Retrieval:** pick the document with the highest score. This is **top-1** retrieval.
- **Augmentation:** insert the retrieved text into the prompt.
- **Generation:** the LLM writes the answer from that context.
- **Why RAG?** It gives the LLM private or fresh knowledge without retraining, and reduces hallucination.
- **Two models:** a chat model (`MODEL` in `.env`) for answers and an embedding model (`nomic-embed-text`) for vectors.

## 5. Function reference

| Function | Role |
|---|---|
| `load_document(path)` | Reads every `.txt` in `knowledge/` and returns `{filename: content}` |
| `retrieve(question)` | Baseline keyword search (the question must be a substring of a document) |
| `create_embedding(content)` | Calls `client.embeddings.create(model="nomic-embed-text")` on a local Ollama and returns one vector |
| `cosine_similarity(v1, v2)` | The similarity score |

## Code explained in plain words (no Python knowledge needed)

> New to code? See "Reading the code with no Python knowledge" in the main `README.md`. Short version: `def` teaches a job, `for x in items:` repeats steps for each item, `{ }` with labels is like a menu board (label: value).

**Big idea:** the AI cannot read all your documents every time. So we turn each document into a **list of numbers that captures its meaning** (an *embedding*). A question gets numbers too, and the document whose numbers are **closest** is the one handed to the AI.

### `similarity.py`: how close are two lists of numbers?

```python
def cosine_similarity(vec1, vec2):
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    dot_product = np.dot(v1, v2)
    norm_vec1 = np.linalg.norm(v1)
    norm_vec2 = np.linalg.norm(v2)
    if norm_vec1 == 0 or norm_vec2 == 0:
        return 0.0
    return dot_product / (norm_vec1 * norm_vec2)
```

- `numpy` (`np`) is a tool box for maths on long lists of numbers.
- Think of each list of numbers as an **arrow**. Two arrows that point the same way mean "same meaning". The job gives a score: **1 = same direction, 0 = unrelated**.
- `dot_product` multiplies the two lists position by position and adds it up. `norm` is each arrow's length. Dividing the first by the two lengths gives the score.
- The `if` guards against dividing by zero (an arrow of length 0), which would crash.

### `retriever.py`: loading the documents (and a simple search)

```python
def load_document(file_path):
    documents = {}
    folder = Path("knowledge")
    for file in folder.glob("*.txt"):
        documents[file.name] = file.read_text(encoding='utf-8')
    return documents
```

- `documents = {}` starts an empty menu board. `glob("*.txt")` finds every file in the `knowledge` folder ending in `.txt`. For each one, the file name becomes the label and its text becomes the value. (The `file_path` input is ignored; the folder is fixed.)

```python
def retrieve(question):
    documents = load_document("knowledge")
    question = question.lower()
    for filename, content in documents.items():
        if question in content.lower():
            return filename, content
    return None, None
```

- The **first, simple search**: return the first document that contains your **exact words**. Search for "weather" and it only finds documents that contain that very word, with no understanding of meaning. `None` means "nothing found". Embeddings replace this in `rag.py`.

### `test_retriever.py`

Searches for the word "weather" and prints which file matched.

### `test_embedding.py`: turning text into numbers

```python
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

def create_embedding(content):
    embedding1 = client.embeddings.create(model="nomic-embed-text", input=[content]).data[0].embedding
    return embedding1
```

- This `client` calls **Ollama on your own computer** (address `localhost:11434`; the key is a dummy word). `nomic-embed-text` is a small AI whose only job is to turn text into numbers.
- `create_embedding` is a job others borrow: text in, list of numbers out.
- The rest of the file is a **demo**: it embeds two similar sentences and prints their score, the type of the result and its length. It runs whenever the file is imported, a small side effect.
- `sorted(..., key=lambda item: item.index)` puts the answers back in the order the sentences were sent. `lambda` is a tiny one-line job.

### `rag.py`: the chat that looks things up

```python
documents = load_document("knowledge")
document_embeddings = {}
for filename, content in documents.items():
    document_embeddings[filename] = create_embedding(content)
```

**Once at start-up:** read all documents and compute the numbers for each one, stored under the file's name. Doing it once saves time.

```python
question_embedding = create_embedding(user_input)
best_score = -1
best_document = None
for filename, embedding in document_embeddings.items():
    score = cosine_similarity(question_embedding, embedding)
    if score > best_score:
        best_score = score
        best_document = filename
content = documents[best_document]
```

**For every question:** turn the question into numbers, then go through every document keeping a "best so far" record. Each time a document scores higher than the record, it becomes the new best. At the end `content` is the full text of the closest document.

```python
prompt = f"""Answer the question using only the following information.
content: {content}
Question: {user_input}"""
messages.append({"role": "user", "content": prompt})
```

The **augmented** prompt: the found document plus your question, with the rule "use only this information". It goes to the AI as usual, and the reply is printed and remembered. The loop, exit words and `client` are the same as Day 1.

## 6. Run it

```bash
ollama pull nomic-embed-text       # one time
cd 06_rag_embeddings                           # code reads the "knowledge" folder relative to cwd
python3 test_embedding.py          # sanity check: similarity of two sentences
python3 test_retriever.py          # naive baseline
python3 rag.py                     # full RAG chat (try: "What is MySQL?")
```

## 7. Interview Q&A

**Q: What is RAG and why use it?**
Retrieve relevant text, add it to the prompt, then generate. It adds knowledge without fine-tuning and reduces hallucination.

**Q: Why embeddings instead of keyword search?**
They match meaning, so "forecast" can match "weather" even with no shared words. `retrieve()` shows the limit of keywords: it only finds exact substrings.

**Q: Why cosine similarity?**
It measures the angle between vectors, so document length doesn't dominate.

**Q: What would you change for production?**
Chunk documents, store vectors in a vector DB (FAISS, Chroma, pgvector), return top-k, cache the embeddings, and show source citations.

**Q: What are the risks of top-1 retrieval?**
If the best document is wrong or the answer spans several, the answer will be wrong. Top-k plus a minimum score threshold helps.

## 8. Known issues and limitations
- Whole files are embedded (no chunking). This is fine for tiny files but poor for long ones.
- Embeddings are recomputed every startup, and there is no persistence.
- `load_document(file_path)` ignores its argument and always reads `"knowledge"`.
- `test_embedding.py` runs demo code on import, and `rag.py` imports `create_embedding` from it, so a demo runs on every start. A separate `embeddings.py` would be cleaner.
- The embedding client's URL and model are hard-coded to local Ollama, while the chat client uses `.env`.
- There is always a best document, even if its similarity is low. A threshold would allow "I don't know".
- `messages` stores the full retrieved text for each turn, so the history grows quickly.

## 9. Cheat sheet
```
Index:  text -> embedding -> store
Query:  question -> embedding -> cosine vs all -> best doc -> prompt -> LLM
```
