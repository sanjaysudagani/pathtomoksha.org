"""Safety and integrity checks for build-time responsive image conversion."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import optimize_images


class ImageOptimizationTests(unittest.TestCase):
    def test_preserves_originals_and_prunes_orphaned_derivatives(self):
        with TemporaryDirectory(dir=Path.cwd()) as folder:
            root = Path(folder)
            source = root / "assets/covers/test-cover.png"
            source.parent.mkdir(parents=True)
            Image.new("RGB", (100, 150), "#934422").save(source)
            original_bytes = source.read_bytes()
            output = root / "assets/optimized/images"
            stale = output / "ramayana-cover-240.webp"
            stale.parent.mkdir(parents=True)
            stale.write_bytes(b"orphan")
            archive = root / "local-archive/original-images"
            archive.mkdir(parents=True)
            old_values = {name: getattr(optimize_images, name) for name in ("ROOT", "ARCHIVE", "MANIFEST", "OUTPUT", "REPORT")}
            try:
                optimize_images.ROOT = root
                optimize_images.ARCHIVE = archive
                optimize_images.MANIFEST = archive / "MANIFEST.json"
                optimize_images.OUTPUT = output
                optimize_images.REPORT = root / "reports/image-optimization.json"
                optimize_images.main()
            finally:
                for name, value in old_values.items():
                    setattr(optimize_images, name, value)
            self.assertEqual(source.read_bytes(), original_bytes)
            self.assertFalse(stale.exists())
            self.assertEqual(len(list(output.rglob("*.webp"))), 2)
            manifest = json.loads((archive / "MANIFEST.json").read_text(encoding="utf-8"))
            self.assertEqual([row["path"] for row in manifest["images"]], ["assets/covers/test-cover.png"])

    def test_refuses_symlinked_generated_output(self):
        with TemporaryDirectory(dir=Path.cwd()) as folder:
            root = Path(folder)
            external = root / "external"
            external.mkdir()
            output = root / "assets/optimized/images"
            output.parent.mkdir(parents=True)
            output.symlink_to(external, target_is_directory=True)
            old_values = {name: getattr(optimize_images, name) for name in ("ROOT", "ARCHIVE", "MANIFEST", "OUTPUT", "REPORT")}
            try:
                optimize_images.ROOT = root
                optimize_images.ARCHIVE = root / "local-archive/original-images"
                optimize_images.MANIFEST = optimize_images.ARCHIVE / "MANIFEST.json"
                optimize_images.OUTPUT = output
                optimize_images.REPORT = root / "reports/image-optimization.json"
                with self.assertRaisesRegex(ValueError, "must not be a symlink"):
                    optimize_images.main()
            finally:
                for name, value in old_values.items():
                    setattr(optimize_images, name, value)
