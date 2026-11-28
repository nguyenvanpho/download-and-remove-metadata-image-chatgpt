import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageOps, PngImagePlugin


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/pdz-image-metadata/skills/remove-image-metadata/scripts/clean_images.py"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cleaner = load_module("metadata_cleaner", SCRIPT)
packager = load_module("metadata_packager", ROOT / "tools/package_metadata_plugin.py")


class MetadataPluginTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.output = self.root / "cleaned"

    def source_png(self, name="ảnh có metadata.png", mode="RGBA"):
        path = self.root / name
        image = Image.new(mode, (20, 12), (40, 80, 120, 150) if mode == "RGBA" else (40, 80, 120))
        text = PngImagePlugin.PngInfo()
        text.add_text("Author", "Private author")
        text.add_itxt("XML:com.adobe.xmp", "Private XMP")
        exif = Image.Exif()
        exif[315] = "Private EXIF author"
        image.save(path, pnginfo=text, exif=exif, icc_profile=b"test ICC profile")
        return path

    def test_png_strips_metadata_preserves_pixels_and_original(self):
        source = self.source_png()
        original = source.read_bytes()
        result = cleaner.clean_image(source, self.output)
        with Image.open(source) as before, Image.open(result["output"]) as after:
            self.assertEqual(before.tobytes(), after.tobytes())
            self.assertEqual(after.mode, "RGBA")
            self.assertFalse(after.getexif())
            self.assertFalse(after.info)
        self.assertEqual(source.read_bytes(), original)
        self.assertFalse(result["icc_preserved"])

    def test_keep_icc_is_explicit_and_drops_other_metadata(self):
        result = cleaner.clean_image(self.source_png(), self.output, keep_icc=True)
        with Image.open(result["output"]) as image:
            self.assertEqual(image.info, {"icc_profile": b"test ICC profile"})
            self.assertFalse(image.getexif())
        self.assertTrue(result["icc_preserved"])

    def test_applies_exif_orientation_before_removing_it(self):
        path = self.root / "oriented.jpg"
        image = Image.new("RGB", (15, 8), "red")
        image.paste("blue", (0, 0, 7, 8))
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = "Private author"
        image.save(path, exif=exif)
        result = cleaner.clean_image(path, self.output)
        with Image.open(path) as original, Image.open(result["output"]) as cleaned:
            expected = ImageOps.exif_transpose(original)
            self.assertEqual(cleaned.size, (8, 15))
            self.assertEqual(cleaned.tobytes(), expected.tobytes())
            self.assertFalse(cleaned.getexif())

    def test_jpeg_conversion_flattens_transparency(self):
        path = self.root / "transparent.png"
        Image.new("RGBA", (10, 10), (255, 0, 0, 0)).save(path)
        result = cleaner.clean_image(path, self.output, output_format="jpeg", background="#00ff00")
        with Image.open(result["output"]) as image:
            red, green, blue = image.getpixel((0, 0))
            self.assertEqual(image.format, "JPEG")
            self.assertLess(red, 5)
            self.assertGreater(green, 250)
            self.assertLess(blue, 5)
            self.assertFalse(image.getexif())
            self.assertNotIn("icc_profile", image.info)

    def test_webp_removes_exif_xmp_and_icc(self):
        path = self.root / "metadata.webp"
        exif = Image.Exif()
        exif[315] = "Private author"
        Image.new("RGB", (10, 10), "red").save(
            path, "WEBP", exif=exif, xmp=b"private XMP", icc_profile=b"ICC")
        result = cleaner.clean_image(path, self.output, output_format="preserve")
        with Image.open(result["output"]) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertFalse(image.getexif())
            self.assertNotIn("xmp", image.info)
            self.assertNotIn("icc_profile", image.info)

    def test_resize_keeps_aspect_ratio(self):
        source = self.source_png()
        result = cleaner.clean_image(source, self.output, max_size=10)
        self.assertEqual((result["width"], result["height"]), (10, 6))
        result = cleaner.clean_image(source, self.output, max_size=100)
        self.assertEqual((result["width"], result["height"]), (20, 12))

    def test_preserve_uses_png_for_other_static_formats(self):
        source = self.root / "static.bmp"
        Image.new("RGB", (4, 4)).save(source)
        result = cleaner.clean_image(source, self.output, output_format="preserve")
        self.assertEqual(result["format"], "PNG")

    def test_never_overwrites_existing_outputs_or_input(self):
        source = self.source_png()
        first = cleaner.clean_image(source, source.parent)
        existing = Path(first["output"]).read_bytes()
        second = cleaner.clean_image(source, source.parent)
        self.assertNotEqual(first["output"], second["output"])
        self.assertEqual(Path(first["output"]).read_bytes(), existing)
        self.assertTrue(Path(second["output"]).is_file())

    def test_rejects_animation_and_multipage_tiff(self):
        for extension in ("gif", "tiff"):
            with self.subTest(extension=extension):
                path = self.root / f"multiple.{extension}"
                Image.new("RGB", (5, 5), "red").save(
                    path, save_all=True, append_images=[Image.new("RGB", (5, 5), "blue")])
                with self.assertRaisesRegex(ValueError, "multipage"):
                    cleaner.clean_image(path, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_oversized_images_before_loading(self):
        with patch.object(cleaner, "MAX_PIXELS", 10):
            with self.assertRaisesRegex(ValueError, "megapixel"):
                cleaner.clean_image(self.source_png(), self.output)

    def test_invalid_options_produce_no_output(self):
        source = self.source_png()
        for options in ({"quality": 0}, {"max_size": 0}, {"background": "red"},
                        {"output_format": "gif"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                cleaner.clean_image(source, self.output, **options)
        self.assertFalse(self.output.exists())

    def test_failed_save_removes_partial_output(self):
        source = self.source_png()
        with patch.object(Image.Image, "save", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                cleaner.clean_image(source, self.output)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_cli_batch_reports_partial_success_and_zip(self):
        source = self.source_png()
        invalid = self.root / "broken.png"
        invalid.write_bytes(b"not an image")
        archive = self.root / "results.zip"
        process = subprocess.run(
            [sys.executable, str(SCRIPT), str(source), str(invalid),
             "--output-dir", str(self.output), "--zip", str(archive)],
            capture_output=True, text=True, check=False)
        report = json.loads(process.stdout)
        self.assertEqual(process.returncode, 1, process.stderr)
        self.assertEqual((report["succeeded"], report["failed"]), (1, 1))
        self.assertEqual(len(report["errors"]), 1)
        with zipfile.ZipFile(archive) as zipped:
            self.assertEqual(zipped.namelist(), [Path(report["files"][0]["output"]).name])
            self.assertIsNone(zipped.testzip())

    def test_cli_success_and_existing_zip_is_preserved(self):
        source = self.source_png()
        archive = self.root / "existing.zip"
        command = [sys.executable, str(SCRIPT), str(source), "--output-dir",
                   str(self.output), "--zip", str(archive)]
        first = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        before = archive.read_bytes()
        second = subprocess.run(command, capture_output=True, text=True, check=False)
        report = json.loads(second.stdout)
        self.assertEqual(second.returncode, 1)
        self.assertEqual(archive.read_bytes(), before)
        self.assertEqual(report["succeeded"], 1)
        self.assertIsNone(report["zip"])
        self.assertIn("archive", report["errors"][0])

    def test_archive_is_standalone_and_cleaner_runs_after_extraction(self):
        archive = packager.build_archive(self.root / "packages")
        extracted = self.root / "extracted"
        with zipfile.ZipFile(archive) as zipped:
            self.assertEqual(len(zipped.namelist()), 6)
            self.assertFalse(any("__pycache__" in name for name in zipped.namelist()))
            zipped.extractall(extracted)
        plugin = extracted / "pdz-image-metadata"
        manifest = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        process = subprocess.run(
            [sys.executable, str(plugin / "skills/remove-image-metadata/scripts/clean_images.py"),
             str(self.source_png()), "--output-dir", str(self.output)],
            cwd=extracted, capture_output=True, text=True, check=False)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)["succeeded"], 1)


if __name__ == "__main__":
    unittest.main()
