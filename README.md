# Orbit · OptiBot support assistant

Orbit answers questions from **68 OptiSigns guides** and cites the original articles. A Docker job on GitHub Actions checks 10 English help sections daily at **22:17 UTC**.

[Daily logs](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/workflows/daily.yml) · [Run summaries](docs/runs.md) · [Tests](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/workflows/tests.yml) · [Design and setup](docs/decisions.md) · [Full-size screenshot](docs/playground.png)

**How do I add a YouTube video?** The [YouTube guide](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns) covers Files/Assets → Apps → YouTube.

<a href="docs/playground.png"><img src="docs/playground.png" width="410" alt="OpenAI Playground answer showing four steps and the original YouTube article URL"></a>

## Run locally

Use Python 3.12. Copy `.env.sample` to `.env` and set `OPENAI_API_KEY` for a dedicated OpenAI project. Sync and chat may incur charges.

```sh
python -m pip install -r requirements.txt pytest
python main.py --scrape-only   # data/articles/*.md, no key needed
python main.py                 # sync once and exit
python ask.py                  # ask the question above
python -m pytest -q            # offline tests
```

**Docker** · `docker build -t main.py .` then `docker run --rm --env-file .env main.py`.

**Indexing** · SHA-256 identifies changed guides. Each Markdown part repeats the title and source URL within 3,600 UTF-8 bytes. We count one chunk per indexed part using a 4,096-token window with zero overlap.
