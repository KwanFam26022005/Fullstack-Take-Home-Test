"""Fetch public English help articles and produce deterministic UTF-8 Markdown."""

import html
import re
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

HOST = "https://support.optisigns.com"
ENDPOINT = HOST + "/api/v2/help_center/en-us/articles.json"
YOUTUBE = 360051014713
# Subscribe to entire help sections, including future articles in those sections.
SECTIONS = {
    26324076807315,
    26324652803475,
    26319329063571,
    26398357451923,
    26319006646035,
    26319441450131,
    26318906819091,
    26319069331219,
    26318933920019,
    26324698105235,
}


def fetch(client):
    articles = {}
    page = 1
    while True:
        for attempt in range(4):
            try:
                response = client.get(ENDPOINT, params={"per_page": 100, "page": page})
                response.raise_for_status()
                break
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                status = getattr(exc, "response", None)
                if attempt == 3 or (
                    status is not None
                    and status.status_code not in (429, 500, 502, 503, 504)
                ):
                    raise
                delay = (
                    status.headers.get("Retry-After", "") if status is not None else ""
                )
                time.sleep(min(60, int(delay)) if delay.isdigit() else 2**attempt)
        result = response.json()
        old = len(articles)
        articles.update({a["id"]: a for a in result["articles"]})
        if not result["next_page"]:
            if len(articles) != result["count"]:
                raise ValueError("Incomplete snapshot. Retry the crawl.")
            return articles
        if len(articles) == old:
            raise ValueError("Pagination stalled")
        page += 1


class ArticleMarkdown(MarkdownConverter):
    def convert_soup(self, soup):
        self.targets = {tag["href"][1:] for tag in soup.select("a[href^='#']")}
        return super().convert_soup(soup)

    def convert_a(self, el, text, parent_tags):
        # Zendesk puts empty named anchors immediately before the target heading.
        link = super().convert_a(el, text, parent_tags)
        anchor = el.get("name") or el.get("id")
        if anchor in self.targets and "_noformat" not in parent_tags:
            return f'<a id="{html.escape(anchor)}"></a>{link}'
        return link


def clean(article):
    url = article["html_url"]
    if not url.startswith(HOST + "/hc/en-us/articles/"):
        raise ValueError("Unexpected source URL")
    soup = BeautifulSoup(article["body"] or "", "html.parser")
    for tag in soup.select(
        "script,style,nav,footer,form,button,noscript,.ad,.ads,.advertisement,[role=navigation],[hidden]"
    ):
        tag.decompose()
    for tag in soup.select("img"):
        # Zendesk attachment URLs and base64 blobs add noise to retrieval.
        alt = tag.get("alt", "").strip()
        tag.replace_with(
            alt if alt and not re.search(r"\.(png|gif|jpe?g|webp)$", alt, re.I) else ""
        )
    for tag in soup.select("a[href]"):
        if tag["href"].lower().startswith(("javascript:", "data:")):
            tag.unwrap()
    for tag in soup.select("iframe[src]"):
        link = soup.new_tag("a", href=tag["src"])
        link.string = tag.get("title") or "Video"
        tag.replace_with(link)
    body = (
        ArticleMarkdown(
            heading_style="ATX",
            bullets="-",
            strip=["span"],
            escape_underscores=False,
            escape_asterisks=False,
        )
        .convert_soup(soup)
        .strip()
    )
    if not body:
        raise ValueError(f"Empty article {article['id']}")
    title = " ".join(article["title"].split())
    return f"# {title}\n\nArticle URL: {url}\n\n{body}\n"


def scrape(folder=Path("data/articles")):
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        articles = fetch(client)
    docs = {
        str(i): clean(a)
        for i, a in articles.items()
        if (a["section_id"] in SECTIONS or i == YOUTUBE) and not a.get("draft")
    }
    if len(docs) < 30 or str(YOUTUBE) not in docs:
        raise ValueError("Need at least 30 guides including the YouTube guide")
    folder.mkdir(parents=True, exist_ok=True)
    for key, doc in docs.items():
        (folder / f"{key}.md").write_bytes(doc.encode())
    print(f"Fetched {len(articles)} articles, selected {len(docs)}", flush=True)
    return docs
