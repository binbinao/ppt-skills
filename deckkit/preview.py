"""把 .pptx 渲染为 PDF 与每页 PNG，供 agent 目检。"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


class PreviewError(Exception):
    """预览渲染失败。"""


def _require(binary: str) -> str:
    found = shutil.which(binary)
    if not found:
        raise PreviewError(f"找不到 {binary}。请安装 LibreOffice（soffice）与 poppler（pdftoppm）。")
    return found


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
            "pdf",
            "--outdir",
            str(out),
            str(pptx_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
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
