"""Ask a grounded question using the same store and prompt as the Playground."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from indexer import connect

QUESTION = "How do I add a YouTube video?"


def ask(question):
    client, store = connect()
    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        instructions=Path("prompt.txt").read_text(encoding="utf-8").strip(),
        input=question,
        store=False,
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
