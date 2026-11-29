"""
chroma_store.py  --  step 3: store and search vectors in ChromaDB.

ChromaDB is a vector database. It saves chunk text + embedding + metadata on disk
(./chroma_db), so we do not have to recompute everything in memory on each search,
and it can find the nearest vectors quickly.
"""
import chromadb


# PersistentClient keeps data on disk in ./chroma_db (relative to the folder you
# run the program from) so it survives restarts.
client = chromadb.PersistentClient(
    path="./chroma_db"
)


# A collection is like a table of chunks. get_or_create = reuse it if it exists.
collection = (
    client.get_or_create_collection(
        name="documents"
    )
)


def add_chunks(chunks):
    """Save embedded chunks (from embeddings.embed_chunks) into the collection.

    Chroma wants parallel lists: texts, vectors, unique ids and metadata.
    upsert = insert, or overwrite if the id already exists, so re-running the
    program does not create duplicates.
    """

    documents = []
    embeddings = []
    ids = []
    metadatas = []

    for chunk in chunks:

        documents.append(
            chunk["text"]
        )

        embeddings.append(
            chunk["embedding"]
        )

        # Unique id such as "python.txt_3".
        ids.append(
            f'{chunk["source"]}_'
            f'{chunk["chunk_id"]}'
        )

        # Metadata lets us show where a chunk came from after retrieval.
        metadatas.append({
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"]
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )


def search(
    query_embedding,
    top_k=5
):
    """Return the `top_k` chunks nearest to `query_embedding`.

    The result is Chroma's dict of lists: "documents", "metadatas", "distances"
    (each wrapped in an outer list because Chroma supports several queries at once).
    A smaller distance means a closer match.
    """

    return collection.query(
        query_embeddings=[
            query_embedding
        ],
        n_results=top_k
    )
