"""
test_tools.py  --  quick manual check of the two web tools (no LLM needed).

Run:  python3 test_tools.py
It searches the web, prints the hits, then downloads the first result and prints the
first 2000 characters of its text. If "SEARCH RESULTS" is followed by nothing, the
search returned no hits (for example DuckDuckGo blocked the request).
"""
from tools import (
    search_web,
    read_webpage
)


# Step 1: search for three pages about the topic.
results = search_web(
    "AI agents software development",
    max_results=3
)

print("\nSEARCH RESULTS\n")

# Print title, link and snippet of each hit.
for result in results:
    print(result["title"])
    print(result["url"])
    print(result["snippet"])
    print()


# Step 2: only if the search found something, read the first page.
if results:

    text = read_webpage(
        results[0]["url"]
    )

    print("\nWEBPAGE TEXT\n")
    # Show only the first 2000 characters to keep the output short.
    print(text[:2000])
