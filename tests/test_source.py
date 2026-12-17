import httpx
import pytest

from indexer import parts
from source import HOST, clean, fetch

URL = HOST + "/hc/en-us/articles/123"


def article(body):
    return clean({"id": 123, "title": " Title ", "html_url": URL, "body": body})


def test_clean():
    doc = article("""<nav>Menu</nav><h2>Setup</h2><a href="../help/a">Link</a>
    <pre><code>x = 1
    y = 2</code></pre><div class="ad">Sale</div><script>evil</script>""")
    assert doc.startswith(f"# Title\n\nArticle URL: {URL}")
    assert all(
        x in doc for x in ["## Setup", "[Link](../help/a)", "```", "x = 1\n    y = 2"]
    )
    assert not any(x in doc for x in ["Menu", "Sale", "evil"])


def test_list_and_table():
    doc = article(
        "<ol><li>One</li><li>Two</li></ol><table><tr><th>Guide</th></tr><tr><td>A</td></tr></table>"
    )
    assert "1. One" in doc and "2. Two" in doc and "| Guide |" in doc


def test_empty():
    with pytest.raises(ValueError):
        article("<nav>only</nav>")


@pytest.mark.parametrize("body", ["a" * 9000, "cài đặt 🎬\n\n" * 900, "short"])
def test_bounded_chunks(body):
    doc = article(body)
    blocks = list(parts(doc))
    assert all(len(b) <= 3600 and URL.encode() in b for b in blocks)
    assert (
        "".join(b.decode().split("\n\n", 2)[2] for b in blocks)
        == doc.split("\n\n", 2)[2]
    )


def test_pagination_and_retry(monkeypatch):
    slept = []
    monkeypatch.setattr("source.time.sleep", slept.append)

    def reply(req):
        if not slept:
            return httpx.Response(429, headers={"Retry-After": "2"})
        page = int(req.url.params["page"])
        return httpx.Response(
            200, json={"count": 2, "articles": [{"id": page}], "next_page": page == 1}
        )

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert list(fetch(client)) == [1, 2]
    assert slept == [2]


def test_snapshot_incomplete():
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(
                200, json={"count": 2, "articles": [], "next_page": None}
            )
        )
    ) as client:
        with pytest.raises(ValueError, match="Incomplete"):
            fetch(client)


def test_table_of_contents_keeps_named_destination():
    doc = article(
        '<a href="#Setup">Jump</a><p><a name="Setup"></a></p><h2>Setup guide</h2>'
    )
    assert "[Jump](#Setup)" in doc
    assert '<a id="Setup"></a>' in doc
    assert "## Setup guide" in doc
