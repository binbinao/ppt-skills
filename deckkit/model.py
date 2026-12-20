"""工作区、主题与 slide 文件的加载与解析。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

SLIDE_TYPES = {
    "title",
    "section",
    "bullets",
    "statement",
    "big_number",
    "quote",
    "two_column",
    "table",
    "image",
    "chart",
    "closing",
}

CONTENT_TYPES = {
    "bullets",
    "statement",
    "big_number",
    "quote",
    "two_column",
    "table",
    "image",
    "chart",
}

DEFAULT_THEME: dict[str, Any] = {
    "slide_size": {"width": 13.333, "height": 7.5},
    "colors": {
        "background": "#FFFFFF",
        "surface": "#F5F7FA",
        "text": "#111827",
        "muted": "#4B5563",
        "accent": "#2563EB",
        "on_accent": "#FFFFFF",
        "series": ["#2563EB", "#0EA5E9", "#F59E0B", "#10B981", "#8B5CF6"],
    },
    "fonts": {"heading": "PingFang SC", "body": "PingFang SC"},
    "sizes": {
        "title": 34,
        "subtitle": 18,
        "section": 44,
        "statement": 32,
        "label": 24,
        "body": 18,
        "column": 16,
        "small": 12,
        "metric": 72,
    },
}


class DeckError(Exception):
    """deck 工作区无法加载或无法构建。"""


class SlideError(DeckError):
    """单个 slide 文件格式不合法。"""

    def __init__(self, path: Path, message: str):
        self.path = path
        self.message = message
        super().__init__(f"{path.name}: {message}")


@dataclass
class DeckConfig:
    name: str = "deck"
    title: str = ""
    author: str = ""
    duration_min: float | None = None
    max_slides: int | None = None
    require_notes: bool = True
    output_dir: str = "dist"
    min_font_pt: float = 12.0
    max_bullets: int | None = 6
    max_table_rows: int | None = 7
    max_table_cell_chars: int | None = 40
    max_title_lines: int | None = 2


@dataclass(frozen=True)
class ChartData:
    categories: list[str]
    series: list[tuple[str, list[float]]]
    percent: bool = False
    decimals: int = 0


@dataclass
class Slide:
    path: Path
    index: int
    type: str
    meta: dict[str, Any] = field(default_factory=dict)
    body: str = ""

    @property
    def rel_path(self) -> str:
        return f"slides/{self.path.name}"

    @property
    def title(self) -> str:
        return str(self.meta.get("title", "") or "")

    @property
    def claim(self) -> str:
        return str(self.meta.get("claim", "") or "")

    @property
    def notes(self) -> str:
        return str(self.meta.get("notes", "") or "")

    @property
    def subtitle(self) -> str:
        return str(self.meta.get("subtitle", "") or "")

    def value(self, key: str, default: Any = None) -> Any:
        return self.meta.get(key, default)


@dataclass
class Workspace:
    root: Path
    config: DeckConfig
    theme: dict[str, Any]

    @property
    def slides_dir(self) -> Path:
        return self.root / "slides"


def table_font_size(theme: dict[str, Any]) -> float:
    """表格字号：优先 theme.sizes.table，缺省回退 theme.sizes.column。"""
    sizes = theme.get("sizes", {})
    return float(sizes["table"] if "table" in sizes else sizes["column"])


def _parse_check_limit(checks: dict[str, Any], key: str, default: int) -> int | None:
    if key not in checks:
        return default
    value = checks[key]
    if value is None or value is False:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise DeckError(f"deck.yaml 的 checks.{key} 必须是正整数、false 或 null")
    if value <= 0:
        raise DeckError(f"deck.yaml 的 checks.{key} 必须大于 0")
    return value


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, val in override.items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], val)
        else:
            out[key] = val
    return out


def load_workspace(root: str | Path = ".") -> Workspace:
    path = Path(root).resolve()
    config_path = path / "deck.yaml"
    if not config_path.exists():
        raise DeckError(f"{config_path} 不存在。请先运行 deckkit init <目录> 或在 deck 工作区根目录执行。")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise DeckError("deck.yaml 必须是 YAML mapping")

    checks = raw.get("checks") or {}
    if not isinstance(checks, dict):
        raise DeckError("deck.yaml 的 checks 必须是 mapping")

    config = DeckConfig(
        name=str(raw.get("name", "deck")),
        title=str(raw.get("title", "")),
        author=str(raw.get("author", "")),
        duration_min=raw.get("duration_min"),
        max_slides=raw.get("max_slides"),
        require_notes=bool(raw.get("require_notes", True)),
        output_dir=str(raw.get("output_dir", "dist")),
        min_font_pt=float(raw.get("min_font_pt", checks.get("min_font_pt", 12.0))),
        max_bullets=_parse_check_limit(checks, "max_bullets", 6),
        max_table_rows=_parse_check_limit(checks, "max_table_rows", 7),
        max_table_cell_chars=_parse_check_limit(checks, "max_table_cell_chars", 40),
        max_title_lines=_parse_check_limit(checks, "max_title_lines", 2),
    )

    theme_path = path / "theme.yaml"
    theme_raw: dict[str, Any] = {}
    if theme_path.exists():
        loaded = yaml.safe_load(theme_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise DeckError("theme.yaml 必须是 YAML mapping")
        theme_raw = loaded
    theme = _deep_merge(DEFAULT_THEME, theme_raw)
    return Workspace(root=path, config=config, theme=theme)


FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.S)
TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")


def parse_bullets(body: str) -> list[tuple[int, str]]:
    items: list[tuple[int, str]] = []
    for raw in body.splitlines():
        if not raw.strip():
            continue
        match = re.match(r"^(\s*)-\s+(.*)$", raw)
        if not match:
            items.append((0, raw.strip()))
            continue
        indent = len(match.group(1).replace("\t", "  "))
        level = 1 if indent >= 2 else 0
        items.append((level, match.group(2).strip()))
    return items


def parse_sections(body: str) -> list[tuple[str, str]]:
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = {"heading": line[3:].strip(), "lines": []}
            sections.append(current)
        elif current is not None:
            current["lines"].append(line)
    return [(str(s["heading"]), "\n".join(s["lines"]).strip()) for s in sections]


def _split_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def parse_table_with_alignment(body: str) -> tuple[list[list[str]], list[str]]:
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    table_lines = [line for line in lines if "|" in line]
    if len(table_lines) < 3:
        raise ValueError("表格至少需要表头、分隔行和一行数据")
    header = _split_row(table_lines[0])
    if not TABLE_SEPARATOR_RE.match(table_lines[1]):
        raise ValueError("表格第二行必须是 Markdown 表头分隔行（例如 | --- | --- |）")
    separator = _split_row(table_lines[1])
    if len(separator) != len(header):
        raise ValueError(f"表格表头分隔行列数不一致：表头 {len(header)} 列，分隔行 {len(separator)} 列")
    alignments: list[str] = []
    for cell in separator:
        left = cell.startswith(":")
        right = cell.endswith(":")
        alignments.append("center" if left and right else "right" if right else "left")
    rows = [header]
    for line in table_lines[2:]:
        cells = _split_row(line)
        if len(cells) != len(header):
            raise ValueError(f"表格行列数不一致：表头 {len(header)} 列，此行 {len(cells)} 列")
        rows.append(cells)
    return rows, alignments


def parse_table(body: str) -> list[list[str]]:
    return parse_table_with_alignment(body)[0]


def _decimal_places(raw: str) -> int:
    text = raw.strip()
    if "e" in text.lower():
        text = format(float(text), ".12f").rstrip("0")
    if "." not in text:
        return 0
    return len(text.split(".", 1)[1])


def parse_chart_data_spec(body: str) -> ChartData:
    rows = parse_table(body)
    header = rows[0]
    if len(header) < 2:
        raise ValueError("图表表格至少需要两列：类别列 + 一个数值列")
    categories: list[str] = []
    series: list[tuple[str, list[float]]] = [(name, []) for name in header[1:]]
    percent = False
    decimals = 0
    for row in rows[1:]:
        categories.append(row[0])
        for i, raw in enumerate(row[1:]):
            text = raw.strip()
            is_percent = text.endswith("%")
            value_text = text[:-1].strip() if is_percent else text
            try:
                value = float(value_text)
            except ValueError as exc:
                raise ValueError(f"图表数据必须为数值，得到 {raw!r}") from exc
            percent = percent or is_percent
            decimals = max(decimals, _decimal_places(value_text))
            series[i][1].append(value)
    return ChartData(categories=categories, series=series, percent=percent, decimals=decimals)


def parse_chart_data(body: str) -> tuple[list[str], list[tuple[str, list[float]]]]:
    spec = parse_chart_data_spec(body)
    return spec.categories, spec.series


def parse_slide(path: Path, index: int) -> Slide:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SlideError(path, f"无法读取：{exc}") from exc

    match = FRONTMATTER_RE.match(text)
    if not match:
        raise SlideError(path, "缺少 YAML frontmatter（文件需以 --- 开始和结束）")
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        raise SlideError(path, f"frontmatter YAML 解析失败：{exc}") from exc
    if not isinstance(meta, dict):
        raise SlideError(path, "frontmatter 必须是 YAML mapping")

    slide_type = str(meta.get("type", "") or "").strip()
    if slide_type not in SLIDE_TYPES:
        allowed = ", ".join(sorted(SLIDE_TYPES))
        raise SlideError(path, f"未知 type {slide_type!r}，允许值：{allowed}")

    body = match.group(2).strip()
    slide = Slide(path=path, index=index, type=slide_type, meta=meta, body=body)
    _validate_slide(slide)
    return slide


def _validate_slide(slide: Slide) -> None:
    path, t = slide.path, slide.type
    if t in {"title", "section", "bullets", "statement", "two_column", "table", "chart", "closing"}:
        if not slide.title:
            raise SlideError(path, f"type {t} 需要非空的 title")
    if t == "big_number":
        if slide.value("value") in (None, ""):
            raise SlideError(path, "type big_number 需要 value")
        if not slide.value("label") and not slide.title:
            raise SlideError(path, "type big_number 需要 label 或 title")
    if t == "quote":
        if not (slide.value("quote") or slide.title):
            raise SlideError(path, "type quote 需要 quote 或 title")
    if t == "bullets":
        if not parse_bullets(slide.body):
            raise SlideError(path, "type bullets 的正文需要至少一条要点")
    if t == "two_column":
        sections = parse_sections(slide.body)
        if len(sections) != 2:
            raise SlideError(path, f"type two_column 需要恰好两个 ## 分栏，得到 {len(sections)} 个")
        for heading, body in sections:
            if not heading or not parse_bullets(body):
                raise SlideError(path, "type two_column 每个分栏都需要标题和至少一条要点")
    if t == "table":
        try:
            parse_table(slide.body)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc
    if t == "chart":
        chart_kind = str(slide.value("chart", "bar"))
        if chart_kind not in {"bar", "line"}:
            raise SlideError(path, "chart 字段只能是 bar 或 line")
        try:
            parse_chart_data(slide.body)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc
    if t == "image":
        if not slide.value("image"):
            raise SlideError(path, "type image 需要 image 字段（相对工作区根的路径）")


def iter_slide_files(workspace: Workspace) -> list[Path]:
    if not workspace.slides_dir.is_dir():
        raise DeckError(f"{workspace.slides_dir} 不存在")
    return sorted(workspace.slides_dir.glob("*.md"))


def load_slides(workspace: Workspace) -> list[Slide]:
    files = iter_slide_files(workspace)
    if not files:
        raise DeckError("slides/ 下没有 .md 文件")
    return [parse_slide(path, index) for index, path in enumerate(files)]
