"""
retriever.py  --  scoring helpers for retrieval.

Contains:
    * cosine_similarity()  - how close two vectors are (1 = same direction)
    * semantic_search()    - rank in-memory chunks by meaning only
    * keyword_score()      - fraction of query words found in a text (USED by the app)
    * hybrid_search()      - in-memory ranking that mixes meaning + keywords

Note: the running pipeline (advanced_rag.py) searches through ChromaDB and only
imports keyword_score() from here. semantic_search() and hybrid_search() are
standalone, in-memory versions kept for learning and experiments.
"""
import numpy as np

from embeddings import create_embedding


def cosine_similarity(
    vector1,
    vector2
):
    """Cosine of the angle between two vectors: (v1 . v2) / (|v1| * |v2|)."""

    v1 = np.array(vector1)
    v2 = np.array(vector2)

    return np.dot(v1, v2) / (
        np.linalg.norm(v1)
        *
        np.linalg.norm(v2)
    )


def semantic_search(
    query,
    chunks,
    top_k=5
):
    """Rank embedded `chunks` by meaning similarity to `query` (no keywords)."""

    query_embedding = create_embedding(
        query
    )

    results = []

    for chunk in chunks:

        score = cosine_similarity(
            query_embedding,
            chunk["embedding"]
        )

        results.append({
            "text": chunk["text"],
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"],
            "semantic_score": score
        })

    # Best match first.
    results.sort(
        key=lambda item:
        item["semantic_score"],
        reverse=True
    )

    return results[:top_k]


def keyword_score(
    query,
    text
):
    """Share of the query's distinct words that also appear in `text` (0.0 - 1.0).

    Complements embeddings: exact terms (names, error codes) that a vector can
    blur are rewarded here.
    """

    query_words = set(
        query.lower().split()
    )

    text_words = set(
        text.lower().split()
    )

    # Empty query -> avoid division by zero.
    if not query_words:
        return 0.0

    # Words present in both the query and the text.
    matches = (
        query_words
        &
        text_words
    )

    return len(matches) / len(
        query_words
    )


def hybrid_search(
    query,
    chunks,
    top_k=5,
    semantic_weight=0.7,
    keyword_weight=0.3
):
    """Rank embedded `chunks` using a weighted mix of semantic and keyword scores.

    combined = 0.7 * semantic + 0.3 * keyword (weights are adjustable).
    """

    query_embedding = create_embedding(
        query
    )

    results = []

    for chunk in chunks:

        semantic = cosine_similarity(
            query_embedding,
            chunk["embedding"]
        )

        keyword = keyword_score(
            query,
            chunk["text"]
        )

        combined = (
            semantic * semantic_weight
            +
            keyword * keyword_weight
        )

        results.append({
            "text": chunk["text"],
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"],
            "semantic_score": semantic,
            "keyword_score": keyword,
            "combined_score": combined
        })

    results.sort(
        key=lambda item:
        item["combined_score"],
        reverse=True
    )

    return results[:top_k]
