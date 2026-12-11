"""
tools.py  --  the TOOLBOX of the research agent.

Six functions the LLM can call (agent.py hands them to Ollama as tools):
    search_web                  find web pages for a query
    read_webpage                download a page and extract its text
    add_research_note           store a finding + the evidence behind it
    get_research_notes          read all stored notes
    verify_finding              ask the LLM whether the evidence supports the finding
    get_verified_research_notes only the notes that passed verification

Notes are kept in the module-level list `research_notes` (in memory only).
Each note: {"source", "finding", "evidence", "verified"}.
"""
import requests
import json


from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs
from ollama import chat

# In-memory store of every note collected during a run (lost when the program ends).
research_notes = []

# Ollama model used by verify_finding (agent.py uses the same one).
MODEL = "qwen3:4b"

def search_web(query, max_results=5):
    """
    Search the web using DuckDuckGo.

    Args:
        query: Search query.
        max_results: Maximum number of results.

    Returns:
        A list of search results.
    """

    # Models sometimes send numbers as strings ("3"), so force an int.
    max_results = int(max_results)

    # Ask DuckDuckGo's plain-HTML search page (no API key needed).
    # NOTE: DuckDuckGo may answer scripted requests with a bot-check page (HTTP 202)
    # that has no results; then this function returns an empty list.
    response = requests.get(
        "https://html.duckduckgo.com/html/",
        params={"q": query},
        headers={
            "User-Agent": "Mozilla/5.0"
        },
        timeout=20
    )

    # Raise an exception for 4xx/5xx replies.
    response.raise_for_status()

    # Parse the HTML so we can pick out the result blocks.
    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    results = []

    # Each ".result" block is one search hit; keep only the first max_results.
    for result in soup.select(
        ".result"
    )[:max_results]:

        title_element = result.select_one(
            ".result__title"
        )

        link_element = result.select_one(
            ".result__a"
        )

        snippet_element = result.select_one(
            ".result__snippet"
        )

        # No link means it is not a real result (for example an ad slot): skip it.
        if not link_element:
            continue

        # Turn the HTML pieces into a plain dict; missing parts become "".
        results.append({
            "title": (
                title_element.get_text(
                    " ",
                    strip=True
                )
                if title_element
                else ""
            ),
            "url": link_element.get(
                "href",
                ""
            ),
            "snippet": (
                snippet_element.get_text(
                    " ",
                    strip=True
                )
                if snippet_element
                else ""
            )
        })

    return results


def read_webpage(url):
    """
    Download a webpage and extract its text.

    Args:
        url: Webpage URL.

    Returns:
        Extracted webpage text or an error message.
    """

    # DuckDuckGo links can start with "//", which has no scheme; add https.
    if url.startswith("//"):
        url = "https:" + url

    # Extract the real URL from
    # DuckDuckGo redirect URL
    # (the true address is stored in the "uddg" query parameter).
    parsed_url = urlparse(url)

    if "duckduckgo.com" in parsed_url.netloc:
        params = parse_qs(parsed_url.query)

        if "uddg" in params:
            url = params["uddg"][0]

    try:

        response = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=20
        )

        response.raise_for_status()

    except requests.exceptions.RequestException as e:

        # Return the error as data instead of crashing, so the agent can see it
        # and try another source.
        return {
            "status": "error",
            "url": url,
            "error": str(e)
        }

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    # Remove code and styling so only readable text is left.
    for element in soup(
        ["script", "style", "noscript"]
    ):
        element.decompose()

    text = soup.get_text(
        "\n",
        strip=True
    )

    # Cap the length so one page cannot overflow the model's context window.
    return text[:12000]


def add_research_note(
    source,
    finding,
    evidence
):
    """
    Store an important research finding.
IMPORTANT:
    This tool accepts exactly three arguments:

    source:
        The URL or name of the source.

    finding:
        The specific claim or conclusion
        extracted from the source.

    evidence:
        The text or information from the source
        that supports the finding.

    Do not use title or summary.

    Returns:
        Confirmation message.
    """
    # (The docstring above is also the tool description the LLM reads, which is why
    #  it spells out the exact argument names to stop the model inventing others.)

    # Every new note starts unverified; verify_finding() flips the flag later.
    research_notes.append({
        "source": source,
        "finding": finding,
        "evidence": evidence,
        "verified": False
    })

    return {
        "status": "stored",
        "finding": finding
    }


def get_research_notes():
    """
    Return all research notes collected so far.
    """

    # Return copies so callers cannot change the stored notes by accident.
    return [
        note.copy()
        for note in research_notes
    ]



def mark_note_verified(
    source,
    finding
):
    """
    Mark a matching research note as verified.
    """

    # A note is identified by its (source, finding) pair.
    for note in research_notes:

        if (
            note["source"] == source
            and note["finding"] == finding
        ):
            note["verified"] = True

            return {
                "status": "verified",
                "finding": finding
            }

    # No stored note matches (for example the finding text was reworded).
    return {
        "status": "not_found",
        "finding": finding
    }

def verify_finding(
    source,
    finding,
    evidence
):
    """
    Check whether evidence supports a finding.
    """

    # A second LLM call acts as a fact-checker. format="json" forces valid JSON, so
    # the reply can be parsed with json.loads below.
    response = chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an evidence verification assistant. "
                    "Determine whether the supplied evidence "
                    "supports the supplied finding. "
                    "Return JSON with exactly two fields: "
                    "supported and explanation. "
                    "supported must be true or false."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Source:\n{source}\n\n"
                    f"Finding:\n{finding}\n\n"
                    f"Evidence:\n{evidence}"
                )
            }
        ],
        format="json"
    )

    result = json.loads(
        response.message.content
    )

    # Only findings the checker approves get the verified flag; the report writer
    # uses verified notes only.
    if result["supported"]:

        mark_note_verified(
            source,
            finding
        )

    return result

def get_verified_research_notes():
    """
    Return only verified research notes.
    """

    # Copies of the notes whose verified flag is True.
    return [
        note.copy()
        for note in research_notes
        if note.get("verified", False)
    ]
