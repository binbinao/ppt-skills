import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image, PngImagePlugin

from deckkit.images import (
    ImageError,
    inspect_image,
    normalize_image,
    sha256_bytes,
    sha256_file,
    validate_image,
)


def _image_bytes(image: Image.Image, fmt: str = "PNG", **kwargs) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format=fmt, **kwargs)
    return buffer.getvalue()


class ImageInspectionTests(unittest.TestCase):
    def test_inspect_reads_format_dimensions_and_orientation(self):
        image = Image.new("RGB", (30, 20), (10, 20, 30))
        exif = Image.Exif()
        exif[0x0112] = 6
        data = _image_bytes(image, "JPEG", exif=exif)
        info = inspect_image(data)
        self.assertEqual(info.format, "JPEG")
        self.assertEqual((info.width, info.height), (30, 20))
        self.assertEqual(info.exif_orientation, 6)
        self.assertEqual(info.to_dict()["format"], "JPEG")

    def test_inspect_rejects_invalid_and_empty_data(self):
        for data in (b"", b"not an image", b"\x89PNG\r\n\x1a\nbroken"):
            with self.subTest(data=data[:10]):
                with self.assertRaises(ImageError) as ctx:
                    inspect_image(data)
                self.assertEqual(ctx.exception.code, "invalid-image")

    def test_validate_accepts_png_and_jpeg_but_rejects_gif(self):
        self.assertEqual(validate_image(_image_bytes(Image.new("RGB", (4, 4)))).format, "PNG")
        jpeg = _image_bytes(Image.new("RGB", (4, 4)), "JPEG")
        self.assertEqual(validate_image(jpeg).format, "JPEG")
        gif = _image_bytes(Image.new("P", (4, 4)), "GIF")
        with self.assertRaises(ImageError) as ctx:
            validate_image(gif)
        self.assertEqual(ctx.exception.code, "invalid-image")

    def test_sha256_helpers_match(self):
        data = _image_bytes(Image.new("RGB", (3, 3)))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.png"
            path.write_bytes(data)
            self.assertEqual(sha256_bytes(data), sha256_file(path))


class ImageNormalizationTests(unittest.TestCase):
    def test_normalize_applies_exif_orientation_and_strips_metadata(self):
        image = Image.new("RGB", (2, 4), (200, 10, 10))
        exif = Image.Exif()
        exif[0x0112] = 6
        exif[0x010F] = "SecretCamera"
        source = _image_bytes(image, "JPEG", exif=exif)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.png"
            result = normalize_image(source, target, max_width=100)
            self.assertEqual((result.width, result.height), (4, 2))
            self.assertEqual(result.path, target)
            self.assertEqual(result.format, "PNG")
            self.assertEqual(result.sha256, sha256_file(target))
            self.assertEqual(result.byte_size, target.stat().st_size)
            with Image.open(target) as output:
                self.assertEqual(output.size, (4, 2))
                self.assertEqual(dict(output.getexif()), {})
                self.assertEqual(output.info.get("exif", b""), b"")
            self.assertEqual(validate_image(target).width, 4)
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["out.png"])

    def test_normalize_scales_longest_edge_and_preserves_aspect(self):
        image = Image.new("RGB", (3000, 1500), (1, 2, 3))
        source = _image_bytes(image)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scaled.jpg"
            result = normalize_image(source, target, max_width=1000)
            self.assertEqual((result.width, result.height), (1000, 500))
            self.assertEqual(result.format, "JPEG")
            with Image.open(target) as output:
                self.assertEqual(output.format, "JPEG")
                self.assertEqual(output.size, (1000, 500))

    def test_normalize_flattens_alpha_on_white_for_jpeg(self):
        image = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        source = _image_bytes(image)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "alpha.jpg"
            normalized = normalize_image(source, target)
            self.assertEqual(normalized.format, "JPEG")
            with Image.open(target) as output:
                self.assertEqual(output.mode, "RGB")
                self.assertEqual(output.getpixel((0, 0)), (255, 255, 255))

    def test_normalize_png_keeps_transparency_and_drops_png_metadata(self):
        info = PngImagePlugin.PngInfo()
        info.add_text("Author", "Secret")
        image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        source = _image_bytes(image, "PNG", pnginfo=info)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.png"
            normalize_image(source, target)
            with Image.open(target) as output:
                self.assertEqual(output.mode, "RGBA")
                self.assertEqual(output.getpixel((0, 0))[3], 0)
                self.assertNotIn("Author", output.info)

    def test_normalize_rejects_invalid_source_and_bad_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "out.png"
            with self.assertRaises(ImageError):
                normalize_image(b"broken", missing)
            self.assertFalse(missing.exists())
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [])
            with self.assertRaises(ImageError) as ctx:
                normalize_image(_image_bytes(Image.new("RGB", (2, 2))), Path(tmp) / "out.gif")
            self.assertEqual(ctx.exception.code, "unsupported-output-format")
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [])

    def test_normalize_rejects_non_positive_max_width(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ImageError):
                normalize_image(
                    _image_bytes(Image.new("RGB", (2, 2))),
                    Path(tmp) / "out.png",
                    max_width=0,
                )


if __name__ == "__main__":
    unittest.main()
