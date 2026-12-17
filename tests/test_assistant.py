import os
from types import SimpleNamespace

import pytest
from dotenv import load_dotenv

from ask import QUESTION, ask, validate

URL = "https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns"


def response(answer):
    result = SimpleNamespace(text=f"# Guide\n\nArticle URL: {URL}\n\nSteps")
    search = SimpleNamespace(type="file_search_call", results=[result])
    return SimpleNamespace(output_text=answer, output=[search])


def test_answer_contract():
    validate(response(f"- Open Apps\n- Click Save\n\nArticle URL: {URL}"))
    for bad in [
        "- item\n" * 6 + f"Article URL: {URL}",
        f"Article URL: {URL}-wrong",
        "No sources",
        f"Article URL: {URL}\n" * 4,
    ]:
        with pytest.raises(ValueError):
            validate(response(bad))


@pytest.mark.skipif(
    os.getenv("RUN_LIVE") != "1", reason="Opt in to one paid Responses API call"
)
def test_live_youtube():
    load_dotenv()
    result = ask(QUESTION)
    validate(result)
    text = result.output_text.lower()
    assert URL.lower() in text
    assert all(term in text for term in ("apps", "youtube", "url", "save"))
