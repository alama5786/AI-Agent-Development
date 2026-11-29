"""
main.py  --  entry point of the Advanced RAG app:  python main.py

Flow: read the document -> index it (chunk, embed, store) -> chat loop where each
question is retrieved, reranked and answered from the document only.
Requires Ollama running with `nomic-embed-text` (embeddings) and `qwen3:4b` (chat).
"""
from pathlib import Path

from advanced_rag import (
    build_rag,
    retrieve
)

from generator import (
    generate_answer
)


# Resolve relative to this file (not the current working directory) so the
# script works no matter where it is launched from. The folder is "document".
DOCUMENT_PATH = (
    Path(__file__).resolve().parent
    / "document"
    / "python.txt"
)


def main():
    """Index the document once, then answer questions until the user quits."""

    text = DOCUMENT_PATH.read_text(
        encoding="utf-8"
    )

    print("Building RAG knowledge base...")

    # Indexing: chunk -> embed -> store in ChromaDB.
    build_rag(
        text,
        DOCUMENT_PATH.name
    )

    print(
        "\nAdvanced RAG is ready."
    )

    while True:

        query = input(
            "\nYou : "
        ).strip()

        if query.lower() in {
            "exit",
            "quit"
        }:
            break

        # Retrieval: hybrid search + LLM rerank -> best chunks.
        results = retrieve(
            query,
            top_k=5
        )

        print(
            "\nRetrieved Sources Ranking:"
        )

        for result in results:

            print(
                f"- "
                f"{result['source']} "
                f"(chunk "
                f"{result['chunk_id']})"
            )

        # Generation: answer from those chunks only.
        answer = generate_answer(
            query,
            results
        )

        print(
            "\nRAG :"
        )

        print(answer)


if __name__ == "__main__":
    main()
