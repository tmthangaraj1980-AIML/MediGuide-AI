import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "articles.json"


@lru_cache(maxsize=1)
def load_articles():
    with DATA_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_article(article_id: str):
    return next((article for article in load_articles() if article["id"] == article_id), None)


