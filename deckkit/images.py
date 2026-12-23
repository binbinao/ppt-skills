"""本地图片检查、规范化与元数据处理（离线，不发送网络请求）。"""

from __future__ import annotations

import hashlib
import io
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from PIL.Image import DecompressionBombError

from .model import DeckError

SUPPORTED_FORMATS = frozenset({"PNG", "JPEG"})
DEFAULT_MAX_WIDTH = 2400
MAX_PIXELS = 100_000_000
_ALPHA_MODES = {"RGBA", "LA", "PA"}


class ImageError(DeckError):
    """图片无法识别、格式不受支持或处理失败。"""

    code = "invalid-image"

    def __init__(self, message: str, *, code: str | None = None):
        if code:
            self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class ImageInfo:
    """从图片文件头读取的基本信息。"""

    format: str
    width: int
    height: int
    mode: str
    exif_orientation: int = 1

    def to_dict(self) -> dict[str, object]:
        return {
            "format": self.format,
            "width": self.width,
            "height": self.height,
            "mode": self.mode,
            "exif_orientation": self.exif_orientation,
        }


@dataclass(frozen=True)
class NormalizedImage:
    """规范化输出文件的信息。"""

    path: Path
    format: str
    width: int
    height: int
    sha256: str
    byte_size: int


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _open_image(source: str | Path | bytes | bytearray):
    if isinstance(source, (bytes, bytearray)):
        return Image.open(io.BytesIO(bytes(source)))
    return Image.open(Path(source))


def _source_label(source: str | Path | bytes | bytearray) -> str:
    if isinstance(source, (bytes, bytearray)):
        return "图片数据"
    return Path(source).name or str(source)


def _exif_orientation(image: Image.Image) -> int:
    try:
        value = image.getexif().get(0x0112, 1)
        return int(value) if value else 1
    except (AttributeError, TypeError, ValueError, OSError):
        return 1


def inspect_image(source: str | Path | bytes | bytearray) -> ImageInfo:
    """读取图片尺寸、格式与 EXIF 方向，并校验文件可被 Pillow 完整解析。"""
    label = _source_label(source)
    try:
        with _open_image(source) as image:
            fmt = str(image.format or "")
            width, height = image.size
            mode = image.mode
            orientation = _exif_orientation(image)
        with _open_image(source) as verifier:
            verifier.verify()
    except (UnidentifiedImageError, DecompressionBombError, OSError, ValueError, SyntaxError) as exc:
        raise ImageError(f"无法识别或已损坏的图片：{label}") from exc
    if width <= 0 or height <= 0:
        raise ImageError(f"图片尺寸无效：{label}")
    return ImageInfo(format=fmt, width=width, height=height, mode=mode, exif_orientation=orientation)


def validate_image(
    source: str | Path | bytes | bytearray,
    *,
    allowed_formats: frozenset[str] | set[str] = SUPPORTED_FORMATS,
) -> ImageInfo:
    """校验图片可被识别，且格式属于允许交付的集合。"""
    info = inspect_image(source)
    allowed = {item.upper() for item in allowed_formats}
    if info.format.upper() not in allowed:
        names = "、".join(sorted(allowed))
        raise ImageError(f"不支持的图片格式：{info.format or '未知'}（仅支持 {names}）")
    return info


def _format_for_suffix(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".png":
        return "PNG"
    if suffix in {".jpg", ".jpeg"}:
        return "JPEG"
    raise ImageError(f"输出图片仅支持 .png、.jpg 或 .jpeg 后缀：{path.name}", code="unsupported-output-format")


def _has_alpha(image: Image.Image) -> bool:
    return image.mode in _ALPHA_MODES or "transparency" in image.info


def _flatten_for_format(image: Image.Image, fmt: str) -> Image.Image:
    if fmt == "PNG":
        if _has_alpha(image):
            converted = image.convert("RGBA")
            clean = Image.new("RGBA", converted.size)
            clean.paste(converted)
            return clean
        converted = image.convert("RGB")
        clean = Image.new("RGB", converted.size)
        clean.paste(converted)
        return clean
    if _has_alpha(image):
        converted = image.convert("RGBA")
        background = Image.new("RGB", converted.size, (255, 255, 255))
        background.paste(converted, mask=converted.getchannel("A"))
        return background
    converted = image.convert("RGB")
    clean = Image.new("RGB", converted.size)
    clean.paste(converted)
    return clean


def normalize_image(
    source: str | Path | bytes | bytearray,
    destination: str | Path,
    *,
    max_width: int = DEFAULT_MAX_WIDTH,
) -> NormalizedImage:
    """应用 EXIF 方向、去除元数据、限制最长边并原子写入 PNG 或 JPEG。"""
    if isinstance(max_width, bool) or not isinstance(max_width, int) or max_width <= 0:
        raise ImageError("max_width 必须是正整数", code="invalid-max-width")
    dest = Path(destination)
    fmt = _format_for_suffix(dest)
    label = _source_label(source)
    try:
        with _open_image(source) as opened:
            try:
                opened.seek(0)
            except OSError:
                pass
            if opened.width * opened.height > MAX_PIXELS:
                raise ImageError(f"图片像素过大：{label}")
            try:
                oriented = ImageOps.exif_transpose(opened)
            except (OSError, ValueError, SyntaxError) as exc:
                raise ImageError(f"无法读取图片方向信息：{label}") from exc
            oriented.load()
            width, height = oriented.size
            longest = max(width, height)
            if longest > max_width:
                scale = max_width / float(longest)
                new_width = max(1, int(round(width * scale)))
                new_height = max(1, int(round(height * scale)))
                oriented = oriented.resize((new_width, new_height), Image.Resampling.LANCZOS)
            clean = _flatten_for_format(oriented, fmt)
    except ImageError:
        raise
    except (UnidentifiedImageError, DecompressionBombError, OSError, ValueError, SyntaxError) as exc:
        raise ImageError(f"无法处理图片：{label}") from exc

    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=dest.suffix, dir=str(dest.parent))
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        if fmt == "PNG":
            clean.save(temp_path, format="PNG", optimize=True)
        else:
            clean.save(temp_path, format="JPEG", quality=90, optimize=True)
        sha256 = sha256_file(temp_path)
        byte_size = temp_path.stat().st_size
        os.replace(temp_path, dest)
    except OSError as exc:
        raise ImageError(f"无法写入图片：{dest.name}") from exc
    finally:
        clean.close()
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
    return NormalizedImage(
        path=dest,
        format=fmt,
        width=clean.width,
        height=clean.height,
        sha256=sha256,
        byte_size=byte_size,
    )
