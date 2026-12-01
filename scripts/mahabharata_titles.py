"""Load and validate the editorial chapter-title registry for the pinned edition."""
from __future__ import annotations

import json
import re
from pathlib import Path

from source_locators import XML_ID

ROOT = Path(__file__).resolve().parents[1]
TITLE_FILE = ROOT / "content/translations/mahabharata/chapter-titles.json"
EXPECTED_SOURCE_SHA256 = "35f6808ac45c6ee7386db70afea1f79f4b83a60760904c308fcea0bff2272100"


def chapter_number(node):
    source_id = node.get(XML_ID, "")
    # The pinned TEI labels this Virāṭa chapter "00" between 67 and 69.
    # Keep its source route/section but use its coherent sequence number.
    if source_id == "virāṭaparva__adhyāya_00":
        return 68
    number = node.get("n")
    if number:
        return int(number)
    heading = node.find("{*}head")
    text = " ".join("".join(heading.itertext()).split()) if heading is not None else ""
    match = re.search(r"\d+", text)
    if match:
        return int(match.group())
    source_id = node.get(XML_ID, "")
    match = re.search(r"adhyāya_(\d+)$", source_id)
    return int(match.group(1)) if match else None


def source_divisions(body):
    """Return direct numbered chapters and titled nested chapter divisions."""
    direct, nested = {}, {}
    for book_node in body:
        book = int(book_node.get("n"))
        for section, node in enumerate(book_node, 1):
            if not node.tag.endswith("}div") or not node.get(XML_ID):
                continue
            key = (book, section)
            if key in direct:
                raise ValueError(f"Duplicate source chapter key: {key}")
            direct[key] = {
                "book": book,
                "source_section": section,
                "chapter_number": chapter_number(node),
                "source_id": node.get(XML_ID),
            }
            for child in node.iter():
                if child is node or not child.tag.endswith("}div") or not child.get(XML_ID):
                    continue
                if child.find("{*}head") is None:
                    continue
                source_id = child.get(XML_ID)
                if source_id in nested:
                    raise ValueError(f"Duplicate nested source division: {source_id}")
                nested[source_id] = {
                    "book": book,
                    "source_section": section,
                    "chapter_number": chapter_number(child),
                    "source_id": source_id,
                    "parent_source_id": node.get(XML_ID),
                }
    return direct, nested


def load_title_registry(body, path: Path = TITLE_FILE):
    """Validate every registry row against the frozen source and return lookup maps."""
    if not path.is_file():
        raise ValueError(f"Missing Mahābhārata chapter-title registry: {path}")
    registry = json.loads(path.read_text(encoding="utf-8"))
    if registry.get("schema_version") != 1:
        raise ValueError("Unsupported Mahābhārata chapter-title registry schema")
    if registry.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("Mahābhārata chapter titles target a different source edition")
    source_main, source_nested = source_divisions(body)

    main_rows = registry.get("chapters")
    if not isinstance(main_rows, list):
        raise ValueError("Mahābhārata chapter-title registry has no chapter array")
    main = {}
    for row in main_rows:
        if row.get("title_type") != "editorial descriptive":
            raise ValueError(f"Unexpected chapter title type: {row.get('source_id')}")
        if not isinstance(row.get("title"), str) or not row["title"].strip():
            raise ValueError(f"Empty Mahābhārata chapter title: {row.get('source_id')}")
        key = (int(row["book"]), int(row["source_section"]))
        if key in main:
            raise ValueError(f"Duplicate Mahābhārata chapter title key: {key}")
        source = source_main.get(key)
        if not source or any(row.get(field) != source[field]
                             for field in ("chapter_number", "source_id")):
            raise ValueError(f"Mahābhārata title key differs from source: {key}")
        main[key] = row
    if set(main) != set(source_main):
        missing = sorted(set(source_main) - set(main))
        extra = sorted(set(main) - set(source_main))
        raise ValueError(f"Mahābhārata chapter-title coverage mismatch; missing={missing[:8]}, extra={extra[:8]}")

    nested_rows = registry.get("nested_chapters", [])
    if not isinstance(nested_rows, list):
        raise ValueError("Nested chapter-title registry must be an array")
    nested = {}
    for row in nested_rows:
        source_id = row.get("source_id")
        source = source_nested.get(source_id)
        if not source or any(row.get(field) != source[field]
                             for field in ("book", "source_section", "chapter_number", "parent_source_id")):
            raise ValueError(f"Nested Mahābhārata title differs from source: {source_id}")
        if source_id in nested:
            raise ValueError(f"Duplicate nested Mahābhārata title: {source_id}")
        if row.get("title_type") != "editorial descriptive" or not str(row.get("title", "")).strip():
            raise ValueError(f"Invalid nested Mahābhārata title: {source_id}")
        nested[source_id] = row
    if set(nested) != set(source_nested):
        missing = sorted(set(source_nested) - set(nested))
        extra = sorted(set(nested) - set(source_nested))
        raise ValueError(f"Nested title coverage mismatch; missing={missing}, extra={extra}")
    return main, nested, registry
