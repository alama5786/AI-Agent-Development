"""
embeddings.py  --  step 2: turn text into vectors (embeddings).

An embedding is a list of numbers that captures the MEANING of text. Texts with
similar meaning get similar vectors, which is what makes semantic search possible.
Uses the local Ollama server with the "nomic-embed-text" model.
"""
from openai import OpenAI


# Ollama exposes an OpenAI-compatible API; the api_key is a dummy value.
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


# Embedding model (run `ollama pull nomic-embed-text` once).
MODEL = "nomic-embed-text"


def create_embedding(text):
    """Return the embedding vector (list of floats) for one piece of text."""

    response = client.embeddings.create(
        model=MODEL,
        input=text
    )

    return response.data[0].embedding


def embed_chunks(chunks):
    """Attach an embedding to every chunk produced by chunker.create_chunks().

    Returns:
        list of {"text", "source", "chunk_id", "embedding"} dicts.
    """

    embedded_chunks = []

    for chunk in chunks:

        embedding = create_embedding(
            chunk["text"]
        )

        embedded_chunks.append({
            "text": chunk["text"],
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"],
            "embedding": embedding
        })

    return embedded_chunks
