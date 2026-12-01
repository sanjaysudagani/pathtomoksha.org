#!/usr/bin/env python3
"""Assemble, validate and report the Mahābhārata editorial title registry."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
import json
from pathlib import Path
import re
import tempfile
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

from mahabharata_titles import (EXPECTED_SOURCE_SHA256, TITLE_FILE,
                                load_title_registry, source_divisions)
from sarit import PARVAS

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/mahabharata-devanagari.xml.gz"
WORK = ROOT / "title-work"
REPORT_JSON = ROOT / "reports/mahabharata-chapter-title-progress.json"
REPORT_MD = ROOT / "reports/mahabharata-chapter-title-progress.md"
NESTED_DRAFT = WORK / "drafts/nested-chapters.jsonl"
SMALL_TITLE_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into",
                     "nor", "of", "off", "on", "onto", "or", "over", "per", "the", "to", "up",
                     "via", "with", "within", "without", "under", "upon", "after", "before",
                     "between", "through", "during", "against", "despite"}


def read_jsonl(path: Path):
    if not path.is_file():
        return []
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON at {path}:{number}: {exc}")
    return rows


def drafts_by_key():
    rows = []
    for path in sorted((WORK / "drafts").glob("*.jsonl")):
        if path == NESTED_DRAFT:
            continue
        rows.extend(read_jsonl(path))
    result = {}
    for row in rows:
        key = (int(row["book"]), int(row["source_section"]))
        if key in result:
            raise SystemExit(f"Duplicate title draft for {key}")
        if not isinstance(row.get("title"), str) or not row["title"].strip():
            raise SystemExit(f"Empty title draft for {key}")
        result[key] = row
    return result


def source_body():
    with gzip.open(SOURCE, "rb") as stream:
        raw = stream.read()
    import hashlib
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SOURCE_SHA256:
        raise SystemExit("The source XML differs from the title registry's pinned edition")
    return ET.fromstring(raw).find(".//{*}body")


def registry_row(row, source, outline_ids):
    no_content = not row.get("sanskrit_topic_outlines") and not row.get("fallback_translation_evidence")
    return {
        **source,
        "source_head": row.get("source_head", ""),
        "title": editorial_title_case(row["title"].strip()),
        "title_type": "editorial descriptive",
        "outline_unit_ids": outline_ids,
        "source_evidence_status": "unavailable" if no_content else "available",
        "review_flags": (["source text and outline absent; title is provisional from adjacent chapter context"]
                         if no_content else []),
    }


def editorial_title_case(value: str) -> str:
    """Normalize heading capitalization while preserving IAST and punctuation."""
    pieces = re.split(r"(\s+|[—–:;])", value)
    word_index = 0
    capitalize_next = True
    for index, piece in enumerate(pieces):
        if not piece or piece.isspace() or piece in {"—", "–", ":", ";"}:
            if piece in {"—", "–", ":", ";"}:
                capitalize_next = True
            continue
        compounds = piece.split("-")
        normalized = []
        for compound in compounds:
            lower = compound.lower()
            if word_index == 0 or capitalize_next or lower not in SMALL_TITLE_WORDS:
                compound = compound[:1].upper() + compound[1:].lower()
            else:
                compound = lower
            normalized.append(compound)
            word_index += 1
            capitalize_next = False
        pieces[index] = "-".join(normalized)
    return "".join(pieces)


def assemble():
    body = source_body()
    expected, nested_expected = source_divisions(body)
    drafts = drafts_by_key()
    missing = sorted(set(expected) - set(drafts))
    extra = sorted(set(drafts) - set(expected))
    wrong_numbers = [key for key in set(expected) & set(drafts)
                     if int(drafts[key]["chapter_number"]) != expected[key]["chapter_number"]]
    if missing or extra or wrong_numbers:
        raise SystemExit(json.dumps({"missing": missing[:20], "extra": extra[:20],
                                     "chapter_number_mismatches": wrong_numbers[:20]}))

    input_by_key = {}
    for path in sorted((WORK / "input").glob("book-*.jsonl")):
        for row in read_jsonl(path):
            key = (int(row["book"]), int(row["source_section"]))
            if key in input_by_key:
                raise SystemExit(f"Duplicate title input for {key}")
            input_by_key[key] = row
    if set(input_by_key) != set(expected):
        raise SystemExit("Prepared title inputs do not match all numbered source chapters")
    chapters = []
    for key in sorted(expected):
        item = input_by_key[key]
        source = expected[key]
        if (item["source_id"] != source["source_id"]
                or int(item["chapter_number"]) != source["chapter_number"]):
            raise SystemExit(f"Prepared input does not match source at {key}")
        chapters.append(registry_row({**item, **drafts[key]}, source,
                                    [x["unit_id"] for x in item["sanskrit_topic_outlines"]]))

    nested_inputs = {row["source_id"]: row for row in read_jsonl(WORK / "input/nested.jsonl")}
    nested_drafts = {row["source_id"]: row for row in read_jsonl(NESTED_DRAFT)}
    if len(nested_inputs) != len(nested_expected) or set(nested_inputs) != set(nested_expected):
        raise SystemExit("Prepared nested chapter inputs do not match the source divisions")
    if set(nested_drafts) != set(nested_expected):
        raise SystemExit("Nested title drafts do not cover every titled nested source division")
    nested_chapters = []
    for source_id, source in nested_expected.items():
        item, draft = nested_inputs[source_id], nested_drafts[source_id]
        if any(item.get(field) != source[field]
               for field in ("book", "source_section", "chapter_number", "parent_source_id")):
            raise SystemExit(f"Nested input does not match source for {source_id}")
        nested_chapters.append(registry_row({**item, **draft}, source,
                                             [x["unit_id"] for x in item["sanskrit_topic_outlines"]]))

    counts = Counter(row["book"] for row in chapters)
    registry = {
        "schema_version": 1,
        "source_edition": "Southern recension, Kumbhakonam edition (SARIT)",
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "title_policy": "Editorial English descriptions based on the chapter's direct Sanskrit topic outline and existing English rendering, checked in sequence. They are not traditional titles attributed to Vyāsa.",
        "original_individual_titles": 0,
        "editorial_titles": len(chapters),
        "upaparva_status": "The selected TEI encodes the 18 Parvas and numbered chapter divisions but does not identify Upaparva boundaries. No unverified Upaparva names or ranges are asserted.",
        "parvas": [{"number": n, "name": name, "chapter_count": counts[n]}
                   for n, name in enumerate(PARVAS, 1)],
        "chapters": chapters,
        "nested_chapters": nested_chapters,
    }
    TITLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=TITLE_FILE.parent,
                                     delete=False) as stream:
        json.dump(registry, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        temporary = Path(stream.name)
    temporary.replace(TITLE_FILE)
    validate()
    print(f"Saved {len(chapters)} direct chapter titles and {len(nested_chapters)} nested titles.")


def validate():
    body = source_body()
    main, nested, registry = load_title_registry(body)
    titles = [row["title"] for row in registry["chapters"]]
    duplicates = sorted(title for title, count in Counter(titles).items() if count > 1)
    word_counts = [len(re.findall(r"\b[\w’'-]+\b", title)) for title in titles]
    report = {
        "updated_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
        "source_edition": registry["source_edition"],
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "parvas_total": len(PARVAS),
        "parvas_titled": len(registry["parvas"]),
        "numbered_chapters_expected": len(main),
        "numbered_chapters_titled": len(registry["chapters"]),
        "numbered_chapters_remaining": len(main) - len(registry["chapters"]),
        "nested_source_chapter_divisions_titled": len(nested),
        "editorial_titles": len(registry["chapters"]),
        "source_gap_chapters": [
            {"book": row["book"], "chapter_number": row["chapter_number"], "source_id": row["source_id"],
             "title": row["title"]}
            for row in registry["chapters"] if row.get("source_evidence_status") == "unavailable"],
        "authentic_individual_titles_preserved": registry["original_individual_titles"],
        "traditional_upaparvas_identified_in_selected_edition": 0,
        "upaparva_status": registry["upaparva_status"],
        "chapter_numbers_and_order": "source-validated",
        "all_titles_nonempty": True,
        "source_gap_titles_uncertain": sum(row.get("source_evidence_status") == "unavailable"
                                            for row in registry["chapters"]),
        "duplicate_title_strings": len(duplicates),
        "titles_outside_5_to_15_words": sum(not 5 <= n <= 15 for n in word_counts),
        "min_words": min(word_counts) if word_counts else 0,
        "max_words": max(word_counts) if word_counts else 0,
        "website_integration": "not yet verified",
        "production_deployment": "not yet deployed",
        "public_verification": "not yet verified",
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_MD.write_text(
        "# Mahābhārata chapter-title progress\n\n"
        f"Updated: {report['updated_at']} (Asia/Kolkata)\n\n"
        f"- Parvas titled: {report['parvas_titled']}/{report['parvas_total']}\n"
        f"- Numbered source chapters titled: {report['numbered_chapters_titled']}/{report['numbered_chapters_expected']}\n"
        f"- Nested titled source divisions: {report['nested_source_chapter_divisions_titled']}\n"
        f"- Editorial headings: {report['editorial_titles']}\n"
        f"- Authentic individual titles preserved: {report['authentic_individual_titles_preserved']}\n"
        f"- Provisional titles over source gaps: {report['source_gap_titles_uncertain']} (details in JSON)\n"
        f"- Upaparva boundaries: {report['traditional_upaparvas_identified_in_selected_edition']} identified; the selected TEI does not encode them, so no unsupported ranges are asserted.\n"
        f"- Chapter numbering/order: {report['chapter_numbers_and_order']}\n"
        f"- Duplicate title strings / titles outside 5–15 words: {report['duplicate_title_strings']} / {report['titles_outside_5_to_15_words']}\n"
        f"- Website integration / deployment / live verification: {report['website_integration']} / {report['production_deployment']} / {report['public_verification']}\n",
        encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def progress():
    body = source_body()
    expected, _ = source_divisions(body)
    draft = drafts_by_key()
    per_book = Counter(book for book, _ in draft)
    result = {
        "updated_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
        "source_edition": "Southern recension, Kumbhakonam edition (SARIT)",
        "source_sha256": EXPECTED_SOURCE_SHA256,
        "parvas_total": len(PARVAS),
        "narrative_sequences_in_progress_or_complete": sum(per_book.get(n, 0) > 0 for n in range(1, 19)),
        "chapters_expected": len(expected),
        "chapters_titled": len(set(expected) & set(draft)),
        "chapters_remaining": len(set(expected) - set(draft)),
        "completion_percent": round(100 * len(set(expected) & set(draft)) / len(expected), 2),
        "per_parva": {str(n): {"name": PARVAS[n - 1], "titled": per_book.get(n, 0),
                                "expected": sum(1 for b, _ in expected if b == n)}
                      for n in range(1, 19)},
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_MD.write_text(
        "# Mahābhārata chapter-title progress\n\n"
        f"Updated: {result['updated_at']} (Asia/Kolkata)\n\n"
        f"- Parvas with saved titles: {result['narrative_sequences_in_progress_or_complete']}/{result['parvas_total']}\n"
        f"- Numbered chapters titled: {result['chapters_titled']}/{result['chapters_expected']}\n"
        f"- Chapters remaining: {result['chapters_remaining']}\n"
        f"- Completion: {result['completion_percent']:.2f}%\n\n"
        "Per-Parva totals are recorded in the accompanying JSON. Titles remain editorial drafts until the complete registry passes source and continuity review.\n",
        encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--assemble", action="store_true")
    group.add_argument("--validate", action="store_true")
    group.add_argument("--progress", action="store_true")
    args = parser.parse_args()
    if args.assemble:
        assemble()
    elif args.validate:
        validate()
    else:
        progress()
