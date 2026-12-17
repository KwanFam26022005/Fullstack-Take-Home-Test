"""Ask a grounded question using the same store and prompt as the Playground."""

import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

from indexer import connect

QUESTION = "How do I add a YouTube video?"


def validate(response):
    """Check formatting and provenance of a support answer in the live smoke test."""
    text = response.output_text
    bullets = re.findall(r"^\s*(?:[-*•]|\d+[.)])\s+", text, re.M)
    urls = re.findall(r"Article URL:\s*(https://[^\s]+)", text)
    sources = {
        url
        for call in response.output
        if call.type == "file_search_call"
        for result in call.results or []
        for url in re.findall(r"Article URL:\s*(https://[^\s]+)", result.text)
    }
    if len(bullets) > 5 or not 1 <= len(urls) <= 3 or not set(urls) <= sources:
        raise ValueError("Check list length and citations against retrieved files")


def ask(question):
    client, store = connect()
    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        instructions=Path("prompt.txt").read_text(encoding="utf-8").strip(),
        input=question,
        store=False,
        text={"verbosity": "low"},
        tools=[
            {
                "type": "file_search",
                "vector_store_ids": [store.id],
                "max_num_results": 8,
            }
        ],
        tool_choice="required",
        include=["file_search_call.results"],
    )
    return response


if __name__ == "__main__":
    load_dotenv()
    print(ask(" ".join(sys.argv[1:]) or QUESTION).output_text)
