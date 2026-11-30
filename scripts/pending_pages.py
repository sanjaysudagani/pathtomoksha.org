"""Write pages for the private review reader with the project's existing layout."""
from pathlib import Path

from build import document


def review_document(path, title, body):
    page = document(path, title, body, indexable=False)
    return page.replace('class="site-header"', 'class="site-header review-site-header"', 1)


def write_page(stage: Path, path: str, title: str, body: str):
    destination = stage / path.strip('/') / 'index.html'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(review_document(path, title, body), encoding='utf-8')
