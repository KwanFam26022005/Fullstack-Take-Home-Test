import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from indexer import sync
from source import scrape


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scrape-only", action="store_true")
    args = parser.parse_args()
    load_dotenv()
    counts = dict.fromkeys(
        ("added", "updated", "skipped", "files_indexed", "retired", "failed"), 0
    )
    counts["status"] = "failed"
    try:
        docs = scrape()
        counts["articles"] = len(docs)
        if not args.scrape_only:
            sync(docs, counts)
        counts["status"] = "scrape-only" if args.scrape_only else "success"
    except Exception as exc:
        print(f"Job failed: {type(exc).__name__} {getattr(exc, 'code', '')}")
        return 1
    finally:
        # Each bounded file is one logical chunk, counted only after indexing.
        counts["chunks_embedded"] = counts["files_indexed"]
        counts["chunk_count_basis"] = "one bounded Markdown part per completed file"
        counts["finished_at"] = datetime.now(UTC).isoformat()
        report = json.dumps(counts, indent=2)
        print(report, flush=True)
        Path("data").mkdir(exist_ok=True)
        Path("data/summary.json").write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
