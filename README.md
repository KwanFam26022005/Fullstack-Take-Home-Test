# Orbit · support assistant

A daily Python job turns public help articles into searchable Markdown. The verified run covered **68 guides** in 10 English sections, including [YouTube setup](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns).

[Daily logs](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/workflows/daily.yml) · [Repeat run](https://github.com/KwanFam26022005/Fullstack-Take-Home-Test/actions/runs/50085092473) · [Design and trade-offs](docs/decisions.md)

## Run locally

Use Python 3.12 in a virtual environment. Copy `.env.sample` to `.env` and set `OPENAI_API_KEY` for a dedicated OpenAI project with API billing. The first sync creates **Orbit support**. Later runs reuse it. API calls and storage may incur charges.

```sh
python -m pip install -r requirements.txt pytest
python main.py --scrape-only    # optional, no key needed
python main.py                  # sync once and exit
python ask.py                   # How do I add a YouTube video?
python -m pytest -q             # set RUN_LIVE=1 to include the paid smoke test
```

Alternatively run `docker build -t main.py .` and `docker run --rm --env-file .env main.py`. The container also accepts `-e API_KEY` from the host environment.

## Daily job

Set the Actions secret `OPENAI_API_KEY` and run **Daily sync** manually or wait for 22:17 UTC. Each run publishes a summary and `last-run` JSON artifact. SHA-256 attributes in OpenAI identify changed articles. Only new or changed guides upload. Each Markdown part repeats its source URL and fits within 3,600 UTF-8 bytes, below the 4,096-token static window. The job counts one chunk per indexed part with zero overlap.

## Playground

In [Chat Playground](https://platform.openai.com/chat/edit), paste [the exact prompt](prompt.txt), choose GPT-5.4 mini with low verbosity and enable File Search with the existing **Orbit support** store. Ask the sample question above.

[<img src="docs/playground.png" width="380" alt="Playground answer with four bullets and the YouTube article URL">](docs/playground.png)
