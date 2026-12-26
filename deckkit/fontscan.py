"""本机字体可用性探测，供 deckkit check 提示换字体风险。"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

_FONT_SUFFIXES = {".ttf", ".otf", ".ttc", ".otc", ".dfont", ".fon", ".woff", ".woff2"}

_FONT_DIRS = [
    Path("/System/Library/Fonts"),
    Path("/Library/Fonts"),
    Path.home() / "Library" / "Fonts",
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path.home() / ".fonts",
    Path.home() / ".local" / "share" / "fonts",
    Path("C:/Windows/Fonts"),
]


def _norm(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _fc_families() -> set[str]:
    fc = shutil.which("fc-list")
    if not fc:
        return set()
    try:
        proc = subprocess.run(
            [fc, "--format", "%{family}\n"], capture_output=True, text=True, timeout=10
        )
    except Exception:
        return set()
    return {_norm(line) for line in proc.stdout.splitlines() if line.strip()}


def _scan_font_dirs() -> set[str]:
    names: set[str] = set()
    for directory in _FONT_DIRS:
        if not directory.is_dir():
            continue
        try:
            for path in directory.rglob("*"):
                if path.suffix.lower() in _FONT_SUFFIXES:
                    names.add(_norm(path.stem))
        except OSError:
            continue
    return names


def _windows_font_families() -> set[str]:
    names: set[str] = set()
    try:
        proc = subprocess.run(
            ["reg", "query", r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception:
        return names
    for line in proc.stdout.splitlines():
        if "REG_" not in line:
            continue
        entry = line.rsplit("REG_", 1)[0].strip()
        entry = re.sub(r"\s*\([^)]*\)\s*$", "", entry)
        for part in entry.split("&"):
            if part.strip():
                names.add(_norm(part.strip()))
    return names


@lru_cache(maxsize=1)
def available_fonts() -> set[str]:
    """返回本机可用字体名称的规范化集合；探测失败时返回空集合。"""
    names = _fc_families()
    if names:
        return names
    names = _scan_font_dirs()
    if sys.platform == "win32":
        names |= _windows_font_families()
    return names


def font_available(name: str) -> bool:
    """启发式判断字体是否本机可用：精确匹配，或字体族名与字体文件名互为子串。

    文件名子串匹配有少量误报（例如只有 Arial Narrow 时也判 Arial 可用），
    可接受，因为结果只用于给出 warning。探测不到任何字体清单时按可用处理。
    """
    wanted = _norm(name)
    if not wanted:
        return False
    candidates = available_fonts()
    if not candidates:
        return True
    if wanted in candidates:
        return True
    return any(wanted in candidate or candidate in wanted for candidate in candidates)
