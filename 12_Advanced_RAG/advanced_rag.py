"""
advanced_rag.py  --  the pipeline that ties the stages together.

INDEXING  (build_rag):  text -> chunks -> embeddings -> ChromaDB
RETRIEVAL (retrieve):   question -> embedding -> ChromaDB top-k
                        -> hybrid score (semantic + keyword) -> LLM rerank -> top 3
"Advanced" = hybrid scoring + reranking on top of plain vector search.
"""
from chunker import create_chunks
from embeddings import (
    embed_chunks,
    create_embedding
)

from chroma_store import (
    add_chunks,
    search as chroma_search
)

from retriever import keyword_score
from reranker import rerank


def build_rag(
    text,
    source
):
    """Index one document: chunk it, embed the chunks and store them in ChromaDB.

    Args:
        text:   full document text.
        source: document name stored in each chunk's metadata.
    """

    # 1. Split into overlapping 200-word chunks.
    chunks = create_chunks(
        text,
        source=source,
        chunk_size=200,
        overlap=50
    )

    # 2. One embedding per chunk.
    embedded_chunks = embed_chunks(
        chunks
    )

    # 3. Save to the vector database.
    add_chunks(
        embedded_chunks
    )

    return embedded_chunks


def retrieve(
    query,
    top_k=5
):
    """Find the chunks that best answer `query`.

    Returns:
        the 3 best chunks after reranking (each has source, chunk_id, scores).
    """

    query_embedding = create_embedding(
        query
    )

    # Stage A: vector search in ChromaDB for the `top_k` nearest chunks.
    semantic_results = chroma_search(
        query_embedding,
        top_k=top_k
    )

    candidates = []

    # Chroma returns lists wrapped in one more list (one entry per query); [0]
    # selects our single query.
    documents = (
        semantic_results["documents"][0]
    )

    metadatas = (
        semantic_results["metadatas"][0]
    )

    distances = (
        semantic_results["distances"][0]
    )

    # Stage B: hybrid scoring of each candidate.
    for i in range(len(documents)):

        text = documents[i]

        metadata = metadatas[i]

        distance = distances[i]

        # Convert distance (smaller = closer) into a similarity (bigger = closer).
        semantic = 1 / (
            1 + distance
        )

        # Exact-word overlap with the question.
        keyword = keyword_score(
            query,
            text
        )

        # Weighted mix: 70% meaning, 30% keywords.
        combined = (
            0.7 * semantic
            +
            0.3 * keyword
        )

        candidates.append({
            "text": text,
            "source": metadata["source"],
            "chunk_id": metadata["chunk_id"],
            "semantic_score": semantic,
            "keyword_score": keyword,
            "combined_score": combined
        })

    candidates.sort(
        key=lambda item:
        item["combined_score"],
        reverse=True
    )

    candidates = candidates[:top_k]
    # Show the candidates before reranking (useful to see what reranking changes).
    print(                "\nRetrieved Sources Candidates:"
            )
    
    for candidate in candidates:
    
        print(
                    f"- "
                    f"{candidate['source']} "
                    f"(chunk "
                    f"{candidate['chunk_id']})"
                )
    
    # Stage C: the LLM re-scores the candidates and keeps the best 3.
    return rerank(
        query,
        candidates,
        top_k=3
    )
