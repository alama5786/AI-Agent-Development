"""
chunker.py  --  step 1 of the pipeline: split a long document into chunks.

Why chunk?
    Embedding a whole document gives one vague vector, and we could never paste it
    all into the LLM prompt. Small chunks give precise vectors, so retrieval can
    return just the relevant passage.
"""


def create_chunks(
        text,
        source,
        chunk_size = 200,
        overlap = 50
):
    """Split `text` into overlapping chunks of words.

    Args:
        text:       the full document text.
        source:     document name (kept with every chunk so answers can cite it).
        chunk_size: number of words per chunk.
        overlap:    words shared between neighbouring chunks, so a sentence cut at
                    a boundary still appears whole in at least one chunk.
    Returns:
        list of {"text", "source", "chunk_id"} dicts.
    """
    words = text.split()
    chunks = []
    start = 0
    chunk_id = 0

    # Slide a window over the words. The step is chunk_size - overlap, so each new
    # window starts `overlap` words before the previous one ended.
    while start < len(words):
        end = start+chunk_size
        chunk_text = " ".join(
            words[start:end]
        )
        chunks.append({
            "text": chunk_text,
            "source":source,
            "chunk_id":chunk_id
        })

        chunk_id +=1
        start += chunk_size-overlap
    return chunks
