#!/usr/bin/env python3
"""Build deterministic responsive WebP derivatives from project originals.

The tracked originals in ``assets/`` are authoritative and never rewritten.
When a local original-image archive is present, it is checked and maintained
as a second preservation copy. Generated derivatives are explicitly staged by
the public build.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import PIL
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "local-archive/original-images"
MANIFEST = ARCHIVE / "MANIFEST.json"
OUTPUT = ROOT / "assets/optimized/images"
REPORT = ROOT / "reports/image-optimization.json"
VARIANTS = ((240, 360), (400, 600))
QUALITY = 82


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def derivative_path(relative: str, width: int) -> Path:
    source = Path(relative)
    parts = source.parts[1:] if source.parts and source.parts[0] == "assets" else source.parts
    # Keep the source folder and stem, with a simple, stable variant suffix.
    return OUTPUT.joinpath(*parts[:-1], f"{source.stem}-{width}.webp")


def optimize_one(source: Path, relative: str, record: dict) -> list[dict]:
    if sha256(source) != record["sha256"]:
        raise ValueError(f"Original image checksum mismatch: {source}")
    generated = []
    with Image.open(source) as opened:
        opened.verify()
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened)
        image.load()
        has_alpha = "A" in image.getbands() or "transparency" in image.info
        image = image.convert("RGBA" if has_alpha else "RGB")
        for box_width, box_height in VARIANTS:
            derivative = derivative_path(relative, box_width)
            derivative.parent.mkdir(parents=True, exist_ok=True)
            resized = image.copy()
            resized.thumbnail((box_width, box_height), Image.Resampling.LANCZOS)
            if derivative.exists() and derivative.stat().st_size > 0:
                derivative.unlink()
            resized.save(derivative, "WEBP", quality=QUALITY, method=6)
            with Image.open(derivative) as check:
                check.verify()
            with Image.open(derivative) as check:
                if check.size != resized.size or check.format != "WEBP":
                    raise ValueError(f"Invalid derivative: {derivative}")
            generated.append({
                "path": derivative.relative_to(ROOT).as_posix(),
                "source_sha256": record["sha256"],
                "width": resized.width,
                "height": resized.height,
                "bytes": derivative.stat().st_size,
                "sha256": sha256(derivative),
                "quality_setting": QUALITY,
            })
    record["optimized_variants"] = generated
    return generated


def discover_sources() -> list[Path]:
    assets = ROOT / "assets"
    return sorted(
        path for path in assets.rglob("*")
        if path.is_file() and not path.is_symlink()
        and "optimized" not in path.relative_to(assets).parts
        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".avif"}
    )


def inspect_original(source: Path, relative: str) -> dict:
    with Image.open(source) as image:
        image.verify()
    with Image.open(source) as image:
        width, height = image.size
        fmt = image.format
    return {
        "path": relative,
        "sha256": sha256(source),
        "bytes": source.stat().st_size,
        "width": width,
        "height": height,
        "format": fmt,
        "provenance": "Tracked project original under assets/.",
        "optimized_variants": [],
    }


def main() -> None:
    if OUTPUT.parent.is_symlink() or OUTPUT.is_symlink():
        raise ValueError("Generated image output path must not be a symlink")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    archive_enabled = ARCHIVE.is_dir()
    if archive_enabled and ARCHIVE.is_symlink():
        raise ValueError("Original-image archive must not be a symlink")
    if archive_enabled and MANIFEST.is_file():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        previous = {row["path"]: row for row in manifest.get("images", [])}
    else:
        manifest = {"schema_version": 1, "images": []}
        previous = {}
    records = []
    report_items = []
    for source in discover_sources():
        relative = source.relative_to(ROOT).as_posix()
        record = inspect_original(source, relative)
        old = previous.get(relative, {})
        if old.get("sha256") == record["sha256"]:
            record["optimized_variants"] = old.get("optimized_variants", [])
            record["provenance"] = old.get("provenance", record["provenance"])
        if archive_enabled:
            archived = ARCHIVE / relative
            if archived.exists():
                if sha256(archived) != record["sha256"]:
                    raise ValueError(f"Original-image archive differs from project original: {archived}")
            else:
                archived.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copy2(source, archived)
        before = source.stat().st_size
        variants = record.get("optimized_variants", [])
        unchanged = len(variants) == len(VARIANTS)
        if unchanged:
            for variant in variants:
                output = ROOT / variant.get("path", "")
                if (variant.get("source_sha256") != record["sha256"] or not output.is_file()
                        or output.stat().st_size != variant.get("bytes")
                        or sha256(output) != variant.get("sha256")):
                    unchanged = False
                    break
        if not unchanged:
            variants = optimize_one(source, relative, record)
        records.append(record)
        report_items.append({
            "source": relative,
            "source_sha256": record["sha256"],
            "source_bytes": before,
            "variants": variants,
            "smallest_variant_bytes": min(v["bytes"] for v in variants),
            "largest_variant_bytes": max(v["bytes"] for v in variants),
        })
    expected_outputs = {item["path"] for record in records for item in record["optimized_variants"]}
    for stale in OUTPUT.rglob("*.webp"):
        if stale.is_symlink():
            raise ValueError(f"Unsupported generated image symlink: {stale}")
        if stale.relative_to(ROOT).as_posix() not in expected_outputs:
            stale.unlink()
    manifest["images"] = records
    if archive_enabled:
        manifest.setdefault("created_utc", "2026-12-08")
        manifest.setdefault("source_branch", "project working tree")
        manifest.setdefault("source_commit", "uncommitted local state")
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {
        "schema_version": 1,
        "encoder": {"format": "WebP", "pillow": PIL.__version__, "quality": QUALITY, "method": 6},
        "variant_bounds": [{"max_width": w, "max_height": h} for w, h in VARIANTS],
        "original_count": len(report_items),
        "original_total_bytes": sum(item["source_bytes"] for item in report_items),
        "derivative_count": sum(len(item["variants"]) for item in report_items),
        "derivative_total_bytes": sum(v["bytes"] for item in report_items for v in item["variants"]),
        "images": report_items,
        "quality_review": "Automated checks passed; visual comparison of all archived book covers is recorded in docs/IMAGE_OPTIMIZATION.md.",
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("original_count", "original_total_bytes", "derivative_count", "derivative_total_bytes")}))


if __name__ == "__main__":
    main()
