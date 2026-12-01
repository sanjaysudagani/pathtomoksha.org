#!/usr/bin/env python3
"""Recalculate a local Mahābhārata publication report from source manifests and build output."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = ROOT / "local-translation/complete-translations/assembly-manifest.json"
PACKAGE = ROOT / "content/packages/mahabharata-complete-translation.json.gz"
PREVIOUS = ROOT / "content/packages/mahabharata-import-manifest.json.gz"
INVENTORY = ROOT / "docs/sarit-inventory.json"
SOURCE = ROOT / "sources/mahabharata-devanagari.xml.gz"
DIST = ROOT / "dist"
REPORTS = ROOT / "reports"
PUBLIC_BASELINE = REPORTS / "mahabharata-publication-baseline.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_chapter_routes() -> set[tuple[int, int]]:
    xml_id = "{http://www.w3.org/XML/1998/namespace}id"
    with gzip.open(SOURCE, "rb") as stream:
        body = ET.parse(stream).find(".//{*}body")
    return {
        (int(book.get("n")), position)
        for book in body
        for position, node in enumerate(book, 1)
        if node.tag.endswith("}div") and node.get(xml_id)
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-status", choices=("not-run", "passed", "failed"), default="not-run")
    parser.add_argument("--test-status", choices=("not-run", "passed", "failed"), default="not-run")
    parser.add_argument("--deployment-status", choices=("not-started", "passed", "failed"), default="not-started")
    parser.add_argument("--accessibility-status", choices=("not-checked", "passed", "failed"), default="not-checked")
    args = parser.parse_args()

    assembly = load_json(ASSEMBLY)
    inventory = load_json(INVENTORY)
    with gzip.open(PACKAGE, "rt", encoding="utf-8") as stream:
        manifest = json.load(stream)
    with gzip.open(PREVIOUS, "rt", encoding="utf-8") as stream:
        previous = json.load(stream)

    entries = manifest["entries"]
    locators = [entry["unit_id"] for entry in entries]
    duplicates = len(locators) - len(set(locators))
    by_book = Counter(int(entry["book"]) for entry in entries)
    chapter_routes = source_chapter_routes()
    by_chapter = {(int(entry["book"]), int(entry["section"])) for entry in entries} & chapter_routes
    previous_chapters = {
        (int(entry["book"]), int(entry["section"]))
        for entry in previous["entries"]
    } & chapter_routes
    verse_kinds = {"verse group", "edition note / verse group"}
    verse_entries = [entry for entry in entries if entry.get("kind") in verse_kinds]
    verse_records = len(verse_entries)
    expected_units = int(assembly["applicable_units"]) - int(manifest["original_english_source_annotations"])
    required_fields = ("source", "iast", "synonyms", "english")
    incomplete_entries = [entry for entry in entries
                          if not all(isinstance(entry.get(field), str) and entry[field].strip()
                                     for field in required_fields)]
    incomplete = len(incomplete_entries)
    incomplete_verses = sum(entry.get("kind") in verse_kinds for entry in incomplete_entries)

    parva_pages = sum((DIST / f"mahabharata/sarit/{book}/index.html").is_file() for book in range(1, 19))
    chapter_pages = list((DIST / "mahabharata/sarit").glob("*/section-*/index.html"))
    source_chapters = len(chapter_routes)
    built_chapters = sum((DIST / f"mahabharata/sarit/{book}/section-{section}/index.html").is_file()
                         for book, section in chapter_routes)
    baseline = load_json(PUBLIC_BASELINE) if PUBLIC_BASELINE.is_file() else {}
    previous_public_pages = baseline.get("public_chapter_pages")
    report = {
        "generated_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
        "source_edition": inventory["edition"],
        "source_sha256": manifest["source_sha256"],
        "source_parvas": 18,
        "published_parvas": parva_pages,
        "remaining_parvas": 18 - parva_pages,
        "source_chapter_divisions": source_chapters,
        "published_source_chapter_divisions": built_chapters,
        "remaining_source_chapter_divisions": source_chapters - built_chapters,
        "chapter_pages_in_build": len(chapter_pages),
        "previously_public_chapter_pages": previous_public_pages,
        "new_public_chapter_pages": (max(0, len(chapter_pages) - previous_public_pages)
                                     if isinstance(previous_public_pages, int) else None),
        "previously_translation_covered_chapters": len(previous_chapters),
        "newly_translation_covered_chapters": len(by_chapter - previous_chapters),
        "translated_chapters_total": len(by_chapter),
        "remaining_translation_uncovered_chapters": source_chapters - len(by_chapter),
        "source_units": int(assembly["source_units"]),
        "assembly_applicable_units": int(assembly["applicable_units"]),
        "original_english_source_annotations_preserved": int(manifest["original_english_source_annotations"]),
        "translation_applicable_units": expected_units,
        "published_translation_units": len(entries),
        "remaining_translation_units": max(0, expected_units - len(entries)),
        "applicable_verse_records": verse_records,
        "published_verse_records": verse_records - incomplete_verses,
        "remaining_verse_records": incomplete_verses,
        "published_parva_counts": {str(book): by_book.get(book, 0) for book in range(1, 19)},
        "completion_percent": round(100 * len(entries) / expected_units, 2) if expected_units else 0,
        "missing_translation_records": max(0, expected_units - len(entries)),
        "duplicate_translation_records": duplicates,
        "records_missing_one_or_more_fields": incomplete,
        "four_field_validation": "passed" if not incomplete and duplicates == 0 and len(entries) == expected_units else "failed",
        "website_build": args.build_status,
        "release_tests": args.test_status,
        "production_deployment": args.deployment_status,
        "public_accessibility_verification": args.accessibility_status,
        "latest_checkpoints": [
            "local-translation/complete-translations/assembly-manifest.json",
            "content/packages/mahabharata-complete-translation.json.gz",
            "local-translation/mahabharata-progress.md",
        ],
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "mahabharata-publication-progress.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = f"""# Mahābhārata publication progress

Updated: {report['generated_at']} (Asia/Kolkata)

| Measure | Count/status |
| --- | ---: |
| Source parvas | {report['source_parvas']} |
| Built parva pages | {report['published_parvas']} |
| Source chapter divisions | {report['source_chapter_divisions']} |
| Built source chapter divisions / remaining | {report['published_source_chapter_divisions']} / {report['remaining_source_chapter_divisions']} |
| Chapter pages in build (including closing material) | {report['chapter_pages_in_build']} |
| Previously public / newly created chapter URLs | {report['previously_public_chapter_pages']} / {report['new_public_chapter_pages']} |
| Previously translation-covered chapters | {report['previously_translation_covered_chapters']} |
| Newly translation-covered chapters | {report['newly_translation_covered_chapters']} |
| Remaining untranslated chapters | {report['remaining_translation_uncovered_chapters']} |
| Source units | {report['source_units']:,} |
| Sanskrit-bearing translated units | {report['published_translation_units']:,} / {report['translation_applicable_units']:,} |
| Applicable verse records | {report['published_verse_records']:,} / {report['applicable_verse_records']:,} |
| Remaining translation records | {report['remaining_translation_units']} |
| Completion | {report['completion_percent']:.2f}% |
| Missing / duplicate / incomplete field records | {report['missing_translation_records']} / {report['duplicate_translation_records']} / {report['records_missing_one_or_more_fields']} |
| Four-field validation | {report['four_field_validation']} |
| Build / release tests | {report['website_build']} / {report['release_tests']} |
| Production deployment | {report['production_deployment']} |
| Public accessibility check | {report['public_accessibility_verification']} |

Two original English editorial annotations remain in the source as notes; they are not counted as Sanskrit translation records. The translated corpus is first-pass material and remains unreviewed.

Latest checkpoints: {', '.join(f'`{item}`' for item in report['latest_checkpoints'])}.
"""
    (REPORTS / "mahabharata-publication-progress.md").write_text(summary, encoding="utf-8")
    print(f"Publication report saved: {report['published_translation_units']:,}/{expected_units:,} translated units; {parva_pages}/18 parvas; {len(chapter_pages)} chapter pages.")


if __name__ == "__main__":
    main()
