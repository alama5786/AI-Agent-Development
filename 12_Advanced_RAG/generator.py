"""
generator.py  --  step 6 (the "G" in RAG): write the final answer.

The reranked chunks are pasted into the prompt as context and the LLM is told to
answer ONLY from them. This keeps answers grounded in our document and reduces
hallucination.
"""
from openai import OpenAI


# Local Ollama server (OpenAI-compatible API; the api_key is a dummy value).
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


# Chat model used to write the answer.
MODEL = "qwen3:4b"


def generate_answer(
    query,
    results
):
    """Answer `query` using only the text of the retrieved `results` chunks."""

    # Join the chunk texts into one context block.
    context = "\n\n".join(
        result["text"]
        for result in results
    )

    # The rules make the model admit when the context has no answer.
    prompt = f"""
Answer the user's question using
only the provided context.

Context:
{context}

Question:
{query}

Rules:

1. Use only the provided context.
2. Do not invent information.
3. If the answer is not present,
   say that the information is
   not available.
4. Give a clear and concise answer.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return (
        response
        .choices[0]
        .message
        .content
        .strip()
    )
