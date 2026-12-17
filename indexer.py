"""Remote state lives on the vector files. Each bounded part carries its own URL."""

import hashlib
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress

from openai import NotFoundError, OpenAI

OWNER = "orbit-sync-v1"
STRATEGY = {
    "type": "static",
    "static": {"max_chunk_size_tokens": 4096, "chunk_overlap_tokens": 0},
}


def connect(create=False):
    key = (os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY") or "").strip()
    # Docker --env-file retains wrapping quotes that dotenv normally removes.
    if len(key) >= 2 and key[0] in (chr(34), chr(39)) and key[-1] == key[0]:
        key = key[1:-1]
    if not key:
        raise ValueError("Missing API key")
    client = OpenAI(api_key=key, timeout=60)
    stores = client.vector_stores
    if store_id := os.getenv("VECTOR_STORE_ID"):
        return client, stores.retrieve(store_id)
    matches = [
        s for s in stores.list(limit=100) if (s.metadata or {}).get("pipeline") == OWNER
    ]
    if len(matches) == 1:
        return client, matches[0]
    if not matches and create:
        return client, stores.create(name="Orbit support", metadata={"pipeline": OWNER})
    raise ValueError("Set VECTOR_STORE_ID or run the initial sync first")


def parts(doc):
    # UTF-8 byte size conservatively bounds byte-pair token count.
    title, source, body = doc.split("\n\n", 2)
    header = f"{title}\n\n{source}\n\n"
    limit = 3600 - len(header.encode())
    if limit < 512:
        raise ValueError("Unexpectedly long title or URL")
    while body:
        prefix = body.encode()[:limit].decode(errors="ignore")
        if len(prefix) < len(body):
            for delimiter in ("\n\n", "\n", " "):
                pos = prefix.rfind(delimiter)
                if pos > len(prefix) // 2:
                    prefix = prefix[: pos + len(delimiter)]
                    break
        yield (header + prefix).encode()
        body = body[len(prefix) :]


def attach(client, store, key, digest, number, data):
    file = client.files.create(
        file=(f"{key}-{number}.md", data, "text/markdown"), purpose="assistants"
    )
    try:
        item = client.vector_stores.files.create_and_poll(
            vector_store_id=store,
            file_id=file.id,
            attributes={"owner": OWNER, "article": key, "hash": digest, "part": number},
            chunking_strategy=STRATEGY,
            poll_interval_ms=2500,
            max_wait_seconds=180,
        )
        if item.status != "completed":
            raise RuntimeError(f"Indexing failed for article {key}: {item.status}")
        return item.id
    except Exception:
        retire(client, store, file.id)
        raise


def retire(client, store, file_id):
    # A deleted upload can remain listed in the store. Retry each operation
    # independently so interrupted cleanup does not block subsequent runs.
    with suppress(NotFoundError):
        client.files.delete(file_id)
    with suppress(NotFoundError):
        client.vector_stores.files.delete(file_id, vector_store_id=store)


def reconcile(client, store, key, doc, existing, counts):
    blocks = list(parts(doc))
    digest = hashlib.sha256(b"\x00".join(blocks)).hexdigest()
    current = {}
    for item in existing:
        attr = item.attributes
        if item.status == "completed" and attr["hash"] == digest:
            current[attr["part"]] = item.id
    missing = [i for i in range(len(blocks)) if i not in current]
    for i in missing:
        current[i] = attach(client, store, key, digest, i, blocks[i])
        counts["files_indexed"] += 1
    # Retain the previous version until every replacement is searchable.
    for item in existing:
        if item.id not in current.values():
            retire(client, store, item.id)
            counts["retired"] += 1
    action = "skipped" if not missing else ("updated" if existing else "added")
    counts[action] += 1


def sync(docs, counts):
    client, store = connect(create=True)
    print(f"Vector store: {store.name}", flush=True)
    groups = defaultdict(list)
    for f in client.vector_stores.files.list(vector_store_id=store.id, limit=100):
        if (f.attributes or {}).get("owner") == OWNER:
            groups[f.attributes["article"]].append(f)
    # Bound concurrency across articles. One worker owns all versions of a given article.
    ordered = sorted(docs, key=lambda key: (key != "360051014713", -len(docs[key])))
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = []
        for key in ordered:
            local = dict.fromkeys(
                ("skipped", "updated", "added", "files_indexed", "retired"), 0
            )
            jobs.append(
                (
                    key,
                    local,
                    pool.submit(
                        reconcile, client, store.id, key, docs[key], groups[key], local
                    ),
                )
            )
        for key, local, job in jobs:
            try:
                job.result()
            except Exception as exc:
                print(
                    f"Article {key} failed: {type(exc).__name__} {getattr(exc, 'code', '')}",
                    flush=True,
                )
                counts["failed"] += 1
            finally:
                for k, v in local.items():
                    counts[k] += v
    if counts["failed"]:
        raise RuntimeError("Incomplete sync")
