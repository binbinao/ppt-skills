"""把 .pptx 渲染为 PDF 与每页 PNG，供 agent 目检。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape


class PreviewError(Exception):
    """预览渲染失败。"""


def _require(binary: str) -> str:
    found = shutil.which(binary)
    if not found:
        raise PreviewError(f"找不到 {binary}。请安装 LibreOffice（soffice）与 poppler（pdftoppm）。")
    return found


def _existing_macos_font_dirs() -> list[Path]:
    dirs = [
        Path("/System/Library/Fonts"),
        Path("/System/Library/Fonts/Supplemental"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
    ]
    return [path for path in dirs if path.is_dir()]


def _libreoffice_env(work_dir: Path) -> dict[str, str]:
    """macOS 上为 LibreOffice 生成包含系统字体目录的 fontconfig 配置。

    LibreOffice 26.8 默认只加载自带字体，不生成这份配置时 Songti SC 等系统中文字体
    会被回退并丢失中文字形。调用方已设置 FONTCONFIG_FILE 时保持原样。
    """
    env = dict(os.environ)
    if sys.platform != "darwin" or env.get("FONTCONFIG_FILE"):
        return env
    dirs = _existing_macos_font_dirs()
    if not dirs:
        return env
    config = work_dir / "fonts.conf"
    entries = "\n".join(f"  <dir>{escape(str(path))}</dir>" for path in dirs)
    cache = escape(str(work_dir / "fc-cache"))
    config.write_text(
        "<?xml version=\"1.0\"?>\n"
        "<!DOCTYPE fontconfig SYSTEM \"fonts.dtd\">\n"
        "<fontconfig>\n"
        f"{entries}\n"
        f"  <cachedir>{cache}</cachedir>\n"
        "</fontconfig>\n",
        encoding="utf-8",
    )
    env["FONTCONFIG_FILE"] = str(config)
    return env


def render_preview(pptx_path: Path, dpi: int = 100, out_dir: Path | None = None) -> list[Path]:
    soffice = _require("soffice") if shutil.which("soffice") else _require("libreoffice")
    pdftoppm = _require("pdftoppm")
    pptx_path = Path(pptx_path).resolve()
    if not pptx_path.exists():
        raise PreviewError(f"找不到 PPTX：{pptx_path}")
    out = Path(out_dir).resolve() if out_dir else pptx_path.parent
    out.mkdir(parents=True, exist_ok=True)
    png_dir = out / "png"
    if png_dir.exists():
        for old in png_dir.glob("slide-*.png"):
            old.unlink()
    png_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="deckkit-lo-") as profile:
        cmd = [
            soffice,
            f"-env:UserInstallation=file://{profile}",
            "--headless",
            "--convert-to",
            'pdf:impress_pdf_Export:{"ExportHiddenSlides":{"type":"boolean","value":true}}',
            "--outdir",
            str(out),
            str(pptx_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240, env=_libreoffice_env(Path(profile)))
    pdf_path = out / f"{pptx_path.stem}.pdf"
    if proc.returncode != 0 or not pdf_path.exists():
        raise PreviewError(f"LibreOffice 转 PDF 失败：{proc.stderr or proc.stdout}")

    proc = subprocess.run(
        [pdftoppm, "-png", "-r", str(dpi), str(pdf_path), str(png_dir / "slide")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise PreviewError(f"pdftoppm 渲染 PNG 失败：{proc.stderr or proc.stdout}")
    pages = sorted(png_dir.glob("slide-*.png"))
    if not pages:
        raise PreviewError("没有生成任何 PNG 预览")
    return pages
