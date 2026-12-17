from collections import Counter
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import indexer

DOC = "# Demo\n\nArticle URL: https://support.optisigns.com/hc/en-us/articles/2\n\nHow to start"


@pytest.fixture
def store(monkeypatch):
    files = []
    client = Mock()
    client.files.create.side_effect = [SimpleNamespace(id=f"f{i}") for i in range(20)]

    def poll(file_id, attributes, **kwargs):
        item = SimpleNamespace(id=file_id, status="completed", attributes=attributes)
        files.append(item)
        return item

    client.vector_stores.files.create_and_poll.side_effect = poll
    client.vector_stores.files.list.side_effect = lambda **kw: list(files)
    client.files.delete.side_effect = lambda id: files.__setitem__(
        slice(None), [f for f in files if f.id != id]
    )
    monkeypatch.setattr(
        indexer,
        "connect",
        lambda create: (client, SimpleNamespace(id="vs", name="test")),
    )
    return client, files


def run(text=DOC):
    counts = Counter()
    indexer.sync({"2": text}, counts)
    return +counts


def test_repeat_then_change(store):
    client, files = store
    assert run() == {"added": 1, "files_indexed": 1}
    assert run() == {"skipped": 1}
    assert client.files.create.call_count == 1
    assert run(DOC + " now") == {"updated": 1, "retired": 1, "files_indexed": 1}
    assert [f.id for f in files] == ["f1"]


def test_failed_update_keeps_last_good_version(store):
    client, files = store
    run()
    client.vector_stores.files.create_and_poll.side_effect = RuntimeError()
    with pytest.raises(RuntimeError):
        run(DOC + " new")
    assert [f.id for f in files] == ["f0"]
    client.files.delete.assert_called_once_with("f1")


def test_resume_missing_part_and_leave_unrelated_files_alone(store):
    _, files = store
    files.append(SimpleNamespace(id="other", attributes={}))
    big = DOC + "x" * 8500
    run(big)
    files.pop()
    assert run(big) == {"updated": 1, "files_indexed": 1}
    assert files[0].id == "other"
    assert run(big) == {"skipped": 1}


def test_orphaned_store_reference_is_retired_even_when_file_is_gone(store):
    import httpx
    from openai import NotFoundError

    client, files = store
    run()
    client.files.delete.side_effect = NotFoundError(
        "Already removed",
        response=httpx.Response(
            404, request=httpx.Request("DELETE", "https://example.org")
        ),
        body=None,
    )
    client.vector_stores.files.delete.side_effect = lambda file_id, vector_store_id: (
        files.pop(0)
    )
    assert run(DOC + " new") == {"updated": 1, "files_indexed": 1, "retired": 1}
    client.vector_stores.files.delete.assert_called_once_with(
        "f0", vector_store_id="vs"
    )
    assert run(DOC + " new") == {"skipped": 1}
