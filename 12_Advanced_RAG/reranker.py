"""
reranker.py  --  step 5: re-order candidates with an LLM judge.

Vector + keyword search is fast but approximate. A reranker reads each candidate
together with the question and scores how well it really answers it, then keeps
only the best few. Slower (one LLM call per candidate) but more accurate.
"""
from openai import OpenAI


# Local Ollama server (OpenAI-compatible API; the api_key is a dummy value).
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


# Chat model that acts as the relevance judge.
MODEL = "qwen3:4b"


def rerank(
    query,
    candidates,
    top_k=3
):
    """Score each candidate 0-100 with the LLM and return the best `top_k`.

    Args:
        query:      the user's question.
        candidates: list of chunk dicts (must contain "text").
        top_k:      how many to keep after reranking.
    Returns:
        the top chunks, each with an added "rerank_score".
    """

    scored = []

    for candidate in candidates:

        # Ask for a bare number so the reply is easy to parse.
        prompt = f"""
You are a document relevance evaluator.

User Query:
{query}

Document:
{candidate["text"]}

Give a relevance score from 0 to 100.

100 = directly answers the query
0 = completely irrelevant

Return ONLY the number.
"""

        # temperature=0 -> deterministic, repeatable scores.
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0
        )

        score_text = (
            response.choices[0].message.content.strip()
        )

        # If the model replies with anything but a number, treat it as irrelevant.
        try:
            score = float(score_text)
        except ValueError:
            score = 0

        # Keep all original fields and add the new score.
        scored.append({
            **candidate,
            "rerank_score": score
        })

    scored.sort(
        key=lambda item:
        item["rerank_score"],
        reverse=True
    )

    return scored[:top_k]
