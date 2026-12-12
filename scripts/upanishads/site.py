"""Generate static reading pages for first-pass complete Muktikā translations."""

from __future__ import annotations

from edition_notes import upanishad_note
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "content/sources/upanishads/canonical-inventory.json"
TRANSLATIONS = ROOT / "content/translations/upanishads"
PUBLICATION = TRANSLATIONS / "publication-manifest.json"


def e(value: object) -> str:
    return html.escape(str(value), quote=True)


def inline_markdown(value: str) -> str:
    safe = e(value)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", safe)


def english_html(value: str) -> str:
    blocks: list[str] = []
    paragraph: list[str] = []
    bullets: list[str] = []

    def flush_paragraph() -> None:
        if paragraph:
            blocks.append("<p>" + " ".join(inline_markdown(line) for line in paragraph) + "</p>")
            paragraph.clear()

    def flush_bullets() -> None:
        if bullets:
            blocks.append("<ul>" + "".join(f"<li>{inline_markdown(line)}</li>" for line in bullets) + "</ul>")
            bullets.clear()

    for line in value.splitlines():
        line = line.strip()
        if not line:
            flush_paragraph()
            flush_bullets()
        elif line.startswith("- "):
            flush_paragraph()
            bullets.append(line[2:])
        else:
            flush_bullets()
            paragraph.append(line)
    flush_paragraph()
    flush_bullets()
    return "".join(blocks)


def text_page(book: dict) -> str:
    source = book["source"]
    verify_note = source.get("verification", "")
    sections = []
    for i, record in enumerate(book["records"], 1):
        rid = re.sub(r"[^a-z0-9-]+", "-", record.get("id", f"unit-{i}").lower()).strip("-")
        synonyms = "".join(
            f"<li><strong>{e(item['term'])}</strong> — {e(item['meaning'])}</li>"
            for item in record["synonyms"]
        )
        glosses = f'<ul class="upanishad-glosses">{synonyms}</ul>' if synonyms else ""
        flags = "".join(f"<li>{e(upanishad_note(flag))}</li>" for flag in record.get("review_flags", []))
        review = (f'<details class="upanishad-review"><summary>Editorial review notes</summary><ul>{flags}</ul></details>'
                  if flags else "")
        sections.append(
            f'<section class="ramayana-passage upanishad-passage" id="{e(rid)}">'
            f'<h2 class="passage-number"><a href="#{e(rid)}">{e(record["locator"])}</a></h2>'
            f'<div class="ramayana-layer upanishad-layer upanishad-layer--sa ramayana-layer--sa"><h3>Original Sanskrit</h3>'
            f'<p lang="sa">{e(record["original_sanskrit"]).replace(chr(10), "<br>")}</p></div>'
            f'<div class="ramayana-layer upanishad-layer upanishad-layer--iast ramayana-layer--iast"><h3>Roman transliteration</h3>'
            f'<p lang="sa-Latn">{e(record["roman_transliteration"]).replace(chr(10), "<br>")}</p></div>'
            f'<div class="ramayana-layer upanishad-layer upanishad-layer--glosses ramayana-layer--glosses"><h3>Contextual word meanings</h3>{glosses}</div>'
            f'<div class="ramayana-layer upanishad-layer upanishad-layer--english ramayana-layer--english"><h3>English translation</h3>'
            f'{english_html(record["english_translation"])}</div>{review}</section>'
        )
    return (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a>'
        f'<span aria-hidden="true">/</span><a href="/upanishads/">Muktikā Upaniṣads</a>'
        f'<span aria-hidden="true">/</span><span aria-current="page">{e(book["name_iast"])}</span></nav>'
        f'<header class="reader-title upanishad-title"><p class="eyebrow">Muktikā canon · {e(book["veda"])}</p>'
        f'<h1>{e(book["name_iast"])}</h1><p class="native-title" lang="sa">{e(book["name_devanagari"])}</p>'
        f'<p>First-pass English translation · source collation and editorial review status are shown below.</p>'
        f'<p><strong>Source:</strong> {e(upanishad_note(source["edition"]))}</p>'
        f'<details class="upanishad-review upanishad-source-notes"><summary>Source and collation notes</summary><p>{e(upanishad_note(verify_note))}</p></details></header>'
        f'<nav class="quick-index upanishad-index" aria-label="Sections in this Upaniṣad"><h2>Contents</h2><ol>'
        + "".join(f'<li><a href="#{e(re.sub(r"[^a-z0-9-]+", "-", r.get("id", f"unit-{i}").lower()).strip("-"))}">{e(r["locator"])}</a></li>'
                  for i, r in enumerate(book["records"], 1))
        + '</ol></nav><div class="upanishad-text">' + "".join(sections) + "</div>"
    )


def collection_page(canonical: dict, completed: dict[str, dict]) -> str:
    rows = []
    for item in canonical["upanishads"]:
        book = completed.get(item["id"])
        label = "First-pass translation available" if book else "Translation in progress"
        name = e(item["iast"])
        if book:
            title = f'<a href="/upanishads/{e(item["id"])}/">{name}</a>'
        else:
            title = name
        rows.append(
            f'<li data-search="{e(item["iast"] + " " + item["devanagari"] + " " + item["id"])}"><span class="parva-number">{item["order"]:03}</span><span>{title}</span>'
            f'<span class="upanishad-list-meta">{e(item["veda"])} · {label}</span></li>'
        )
    count = len(completed)
    return (
        '<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a>'
        '<span aria-hidden="true">/</span><span aria-current="page">Muktikā Upaniṣads</span></nav>'
        '<section class="page-intro"><p class="eyebrow">108 texts · five Vedic collections</p>'
        '<h1>Muktikā Upaniṣads</h1><p class="native-title" lang="sa">मुक्तिकोपनिषदः</p>'
        f'<p>All {count} first-pass translations are available to read. Each text is identified by its canonical order and Veda.</p>'
        '<p>Translation drafts and Sanskrit source verification are tracked separately. Follow the source and review notes on each available text.</p></section>'
        '<section class="section-block upanishad-collection" aria-labelledby="upanishad-list-title">'
        '<h2 id="upanishad-list-title">All 108 in canonical order</h2>'
        f'<ol class="upanishad-list">{"".join(rows)}</ol></section>'
    )


def search_titles(paths):
    """Use catalogue anchors while a reading text awaits publication."""
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    return [[item["iast"] + " Upaniṣad", ("/upanishads/" + item["id"] + "/" if "upanishads/" + item["id"] in paths else "/upanishads/#" + item["id"]), item["devanagari"]]
            for item in inventory["upanishads"]]


def build_upanishads(page) -> list[str]:
    canonical = json.loads(INVENTORY.read_text(encoding="utf-8"))
    publication = json.loads(PUBLICATION.read_text(encoding="utf-8"))
    # Keep the translation/source corpus out of the production artifact until
    # publication rights and public access have been explicitly verified.
    if not publication.get("public_access_verified", False):
        content = (
            '<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a>'
            '<span aria-hidden="true">/</span><span aria-current="page">Muktikā Upaniṣads</span></nav>'
            '<section class="page-intro"><p class="eyebrow">Publication review in progress</p>'
            '<h1>Muktikā Upaniṣads</h1><p class="native-title" lang="sa">मुक्तिकोपनिषदः</p>'
            '<p>The Sanskrit source editions and publication permissions are being verified. '
            'The reading texts will be published after that review is complete.</p></section>'
        )
        rows = ''.join(
            f'<li id="{e(item["id"])}" data-search="{e(item["iast"] + " " + item["devanagari"] + " " + item["id"])}">'
            f'<span class="parva-number">{item["order"]:03}</span><span>{e(item["iast"])} · '
            f'<span lang="sa">{e(item["devanagari"])}</span></span><span>{e(item["veda"])}</span></li>'
            for item in canonical["upanishads"])
        content += f'<section class="upanishad-collection"><h2>108 titles in canonical order</h2><ol class="upanishad-list">{rows}</ol></section>'
        page("upanishads", "Muktikā Upaniṣads", content)
        return ["upanishads"]

    books = {}
    for path in sorted(TRANSLATIONS.glob("*.json")):
        book = json.loads(path.read_text(encoding="utf-8"))
        if book.get("translation_status") == "first_pass_complete":
            books[book["id"]] = book
    page("upanishads", "Muktikā Upaniṣads", collection_page(canonical, books))
    paths = ["upanishads"]
    for item in canonical["upanishads"]:
        book = books.get(item["id"])
        if book:
            route = f'upanishads/{item["id"]}'
            page(route, book['name_iast'], text_page(book))
            paths.append(route)
    return paths


def update_publication_manifest(integrated_paths: list[str]) -> None:
    state = json.loads(PUBLICATION.read_text(encoding="utf-8"))
    integrated_ids = {path.rsplit("/", 1)[-1] for path in integrated_paths if path != "upanishads"}
    for item in state["upanishads"]:
        item["integrated"] = item["id"] in integrated_ids
        if not item["integrated"]:
            item["deployed"] = False
    state["locally_integrated_count"] = len(integrated_ids)
    state["deployment"] = "not_started"
    state["public_access_verified"] = False
    PUBLICATION.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
