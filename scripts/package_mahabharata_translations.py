#!/usr/bin/env python3
"""Create the reproducible public package from the assembled translation corpus."""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path
import re
import tempfile

from sarit import HASH as SOURCE_SHA256

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = ROOT / "local-translation/complete-translations/mahabharata-complete.json"
ASSEMBLY_MANIFEST = ROOT / "local-translation/complete-translations/assembly-manifest.json"
OUTPUT = ROOT / "content/packages/mahabharata-complete-translation.json.gz"
REQUIRED = ("source", "iast", "synonyms", "english")
DEVANAGARI = re.compile(r"[\u0900-\u097f]")


def build_package() -> dict:
    rows = json.loads(ASSEMBLY.read_text(encoding="utf-8"))
    assembly = json.loads(ASSEMBLY_MANIFEST.read_text(encoding="utf-8"))
    if assembly.get("all_parvas") != 18 or assembly.get("untranslated_applicable_units") != 0:
        raise ValueError("The assembled corpus is not complete across all parvas")

    entries = []
    seen = set()
    by_book = [0] * 18
    source_annotations = 0
    for row in rows:
        locator = row.get("unit_id")
        if not isinstance(locator, str) or locator in seen:
            raise ValueError(f"Missing or duplicate source locator: {locator!r}")
        seen.add(locator)
        if not row.get("applicable"):
            continue
        if not DEVANAGARI.search(row.get("source", "")):
            # Preserve original English editorial labels in the Sanskrit
            # source, but do not present them as Sanskrit translation records.
            source_annotations += 1
            continue
        missing = [field for field in REQUIRED if not isinstance(row.get(field), str) or not row[field].strip()]
        if missing:
            raise ValueError(f"{locator} is missing required translation fields: {', '.join(missing)}")
        if not isinstance(row.get("source_sha256"), str) or len(row["source_sha256"]) != 64:
            raise ValueError(f"{locator} has no source fingerprint")
        book = int(row["book"])
        if book < 1 or book > 18:
            raise ValueError(f"{locator} has invalid parva number {book}")
        entries.append({
            "unit_id": locator,
            "book": book,
            "section": int(row["section"]),
            "kind": row["kind"],
            "source_sha256": row["source_sha256"],
            "source": row["source"],
            "iast": row["iast"],
            "synonyms": row["synonyms"],
            "english": row["english"],
        })
        by_book[book - 1] += 1

    expected = int(assembly["applicable_units"])
    expected -= source_annotations
    if len(entries) != expected or len(entries) != int(assembly["translated_applicable_units"]) - source_annotations:
        raise ValueError(f"Expected {expected} Sanskrit-bearing translated units, assembled {len(entries)}")
    if any(count == 0 for count in by_book):
        raise ValueError("At least one parva has no translated records")
    return {
        "schema_version": 2,
        "source_sha256": SOURCE_SHA256,
        "review_status": "first-pass; unreviewed",
        "total_source_units": len(rows),
        "applicable_units": len(entries),
        "original_english_source_annotations": source_annotations,
        "parva_counts": by_book,
        "entries": entries,
    }


def main() -> None:
    package = build_package()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=OUTPUT.name, dir=OUTPUT.parent)
    try:
        with os.fdopen(fd, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as stream:
                stream.write(json.dumps(package, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        Path(temporary).replace(OUTPUT)
    finally:
        Path(temporary).unlink(missing_ok=True)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {package['applicable_units']:,} units across 18 parvas")


if __name__ == "__main__":
    main()
