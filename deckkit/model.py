"""工作区、主题与 slide 文件的加载与解析。"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from yaml.constructor import SafeConstructor

from .visual import is_visual_v1


class _FrontmatterLoader(yaml.SafeLoader):
    """按 YAML 1.2 习惯读取 frontmatter，避免把 60:40 解析成六十进制整数。"""


def _construct_colon_int(loader: yaml.Loader, node: yaml.Node) -> int | str:
    value = loader.construct_scalar(node)
    if ":" in value:
        return value
    return SafeConstructor.construct_yaml_int(loader, node)


def _construct_colon_float(loader: yaml.Loader, node: yaml.Node) -> float | str:
    value = loader.construct_scalar(node)
    if ":" in value:
        return value
    return SafeConstructor.construct_yaml_float(loader, node)


_FrontmatterLoader.add_constructor("tag:yaml.org,2002:int", _construct_colon_int)
_FrontmatterLoader.add_constructor("tag:yaml.org,2002:float", _construct_colon_float)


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
    "image_text",
    "image_full",
    "image_grid",
    "image_annotate",
    "cards",
    "process",
    "metrics",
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
    "image_text",
    "image_full",
    "image_grid",
    "image_annotate",
    "cards",
    "process",
    "metrics",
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
        "scrim": "#111827",
        "on_scrim": "#FFFFFF",
        "border": "#E2E8F0",
        "series": ["#2563EB", "#0EA5E9", "#F59E0B", "#10B981", "#8B5CF6"],
    },
    "layout": {
        "margin_x": 0.7,
        "gap": 0.5,
        "card_gap": 0.35,
        "card_padding": 0.3,
        "card_radius": 0.12,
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


DEFAULT_IMAGE_USER_AGENT = "deckkit/0.1.0 (https://github.com/binbinao/ppt-skills)"


class DeckError(Exception):
    """deck 工作区无法加载或无法构建。"""


class SlideError(DeckError):
    """单个 slide 文件格式不合法。"""

    def __init__(self, path: Path, message: str):
        self.path = path
        self.message = message
        super().__init__(f"{path.name}: {message}")


@dataclass
class ImageConfig:
    search_provider: str = "commons"
    generation_provider: str = "inference"
    generation_model: str | None = None
    timeout_sec: float = 300.0
    max_download_mb: int = 20
    max_width: int = 2400
    user_agent: str = DEFAULT_IMAGE_USER_AGENT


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
    max_low_density_ratio: float | None = 0.15
    max_consecutive_text_pages: int | None = 2
    min_visual_page_ratio: float | None = 0.4
    min_bullet_chars: float | None = 12.0
    min_content_fill_ratio: float | None = 0.5
    images: ImageConfig = field(default_factory=ImageConfig)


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

    @property
    def hidden(self) -> bool:
        return bool(self.meta.get("hidden", False))

    @property
    def dark(self) -> bool:
        return bool(self.meta.get("dark", False))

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


def _parse_check_ratio(checks: dict[str, Any], key: str, default: float) -> float | None:
    if key not in checks:
        return default
    value = checks[key]
    if value is None or value is False:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or not 0.0 <= float(value) <= 1.0
    ):
        raise DeckError(f"deck.yaml 的 checks.{key} 必须是 0 到 1 之间的数字、false 或 null")
    return float(value)


def _parse_check_positive_number(checks: dict[str, Any], key: str, default: float) -> float | None:
    if key not in checks:
        return default
    value = checks[key]
    if value is None or value is False:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or float(value) <= 0
    ):
        raise DeckError(f"deck.yaml 的 checks.{key} 必须是正数、false 或 null")
    return float(value)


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

    theme_path = path / "theme.yaml"
    theme_raw: dict[str, Any] = {}
    if theme_path.exists():
        loaded = yaml.safe_load(theme_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise DeckError("theme.yaml 必须是 YAML mapping")
        theme_raw = loaded

    checks = raw.get("checks") or {}
    if not isinstance(checks, dict):
        raise DeckError("deck.yaml 的 checks 必须是 mapping")

    images_raw = raw.get("images")
    if images_raw is None:
        images_raw = {}
    if not isinstance(images_raw, dict):
        raise DeckError("deck.yaml 的 images 必须是 mapping")
    images = _parse_image_config(images_raw)

    legacy_theme = not is_visual_v1(theme_raw)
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
        max_low_density_ratio=_parse_check_ratio(
            checks, "max_low_density_ratio", None if legacy_theme else 0.15
        ),
        max_consecutive_text_pages=_parse_check_limit(
            checks, "max_consecutive_text_pages", None if legacy_theme else 2
        ),
        min_visual_page_ratio=_parse_check_ratio(
            checks, "min_visual_page_ratio", None if legacy_theme else 0.4
        ),
        min_bullet_chars=_parse_check_positive_number(
            checks, "min_bullet_chars", None if legacy_theme else 12.0
        ),
        min_content_fill_ratio=_parse_check_ratio(
            checks, "min_content_fill_ratio", None if legacy_theme else 0.5
        ),
        images=images,
    )

    theme = _deep_merge(DEFAULT_THEME, theme_raw)
    return Workspace(root=path, config=config, theme=theme)


def _parse_image_config(raw: dict[str, Any]) -> ImageConfig:
    search_provider = raw.get("search_provider", "commons")
    if search_provider not in ("commons", "openverse"):
        raise DeckError("deck.yaml 的 images.search_provider 必须是 commons 或 openverse")
    generation_provider = raw.get("generation_provider", "inference")
    if generation_provider not in ("inference", "openai", "gemini"):
        raise DeckError("deck.yaml 的 images.generation_provider 必须是 inference、openai 或 gemini")
    generation_model = raw.get("generation_model")
    if generation_model is not None:
        if not isinstance(generation_model, str) or not generation_model.strip():
            raise DeckError("deck.yaml 的 images.generation_model 必须是非空字符串")
        generation_model = generation_model.strip()

    timeout_raw = raw.get("timeout_sec", 300.0)
    if isinstance(timeout_raw, bool) or not isinstance(timeout_raw, (int, float)):
        raise DeckError("deck.yaml 的 images.timeout_sec 必须是正数")
    timeout_sec = float(timeout_raw)
    if not math.isfinite(timeout_sec) or timeout_sec <= 0:
        raise DeckError("deck.yaml 的 images.timeout_sec 必须是正数")

    def _positive_int(key: str, default: int) -> int:
        value = raw.get(key, default)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise DeckError(f"deck.yaml 的 images.{key} 必须是正整数")
        return value

    max_download_mb = _positive_int("max_download_mb", 20)
    max_width = _positive_int("max_width", 2400)
    user_agent = raw.get("user_agent", DEFAULT_IMAGE_USER_AGENT)
    if not isinstance(user_agent, str) or not user_agent.strip():
        raise DeckError("deck.yaml 的 images.user_agent 必须是非空字符串")
    return ImageConfig(
        search_provider=search_provider,
        generation_provider=generation_provider,
        generation_model=generation_model,
        timeout_sec=timeout_sec,
        max_download_mb=max_download_mb,
        max_width=max_width,
        user_agent=user_agent.strip(),
    )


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

BOLD_RE = re.compile(r"\*\*([^*]+(?:\*(?!\*)[^*]*)*)\*\*")


def parse_inline(text: str) -> list[tuple[str, bool]]:
    """把 **加粗** 片段拆成 (text, bold) 序列；不成对的 ** 按普通文本保留。"""
    parts: list[tuple[str, bool]] = []
    pos = 0
    for match in BOLD_RE.finditer(text):
        if match.start() > pos:
            parts.append((text[pos : match.start()], False))
        parts.append((match.group(1), True))
        pos = match.end()
    if pos < len(text):
        parts.append((text[pos:], False))
    return parts


def is_bullet_body(body: str) -> bool:
    """判断卡片正文是否全部由列表项组成。"""
    lines = [line for line in body.splitlines() if line.strip()]
    return bool(lines) and all(re.match(r"^\s*-\s+", line) for line in lines)


def card_columns(slide: Slide) -> int:
    """读取 cards 的列数，缺省为 3。"""
    return int(slide.value("columns", 3))


def image_text_settings(slide: Slide) -> tuple[str, float]:
    """读取 image_text 的图片位置与比例，缺省 left 与 45。"""
    side = str(slide.value("image_side", "left") or "left").strip()
    ratio = float(slide.value("image_ratio", 45))
    return side, ratio


def process_direction(slide: Slide) -> str:
    """读取 process 的方向，缺省 horizontal。"""
    return str(slide.value("direction", "horizontal") or "horizontal").strip()


IMAGE_FITS = {"contain", "cover"}
IMAGE_FOCUSES = {"center", "top", "bottom", "left", "right"}
IMAGE_ALIGNS = {"left", "center"}


def image_fit_focus(slide: Slide, default_fit: str = "contain") -> tuple[str, str]:
    """读取图片的 fit 与 focus，缺省 contain 与 center。"""
    fit = str(slide.value("fit", default_fit) or default_fit).strip()
    focus = str(slide.value("focus", "center") or "center").strip()
    if fit not in IMAGE_FITS:
        raise ValueError("fit 只能是 contain 或 cover")
    if focus not in IMAGE_FOCUSES:
        raise ValueError("focus 只能是 center、top、bottom、left 或 right")
    return fit, focus


def image_scrim(slide: Slide) -> float:
    """读取 image_full 的 scrim 不透明度，缺省 0.65。"""
    raw = slide.value("scrim", 0.65)
    if raw is None:
        return 0.65
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("image_full 的 scrim 必须是 0 到 0.85 之间的数值")
    value = float(raw)
    if not math.isfinite(value) or not 0.0 <= value <= 0.85:
        raise ValueError("image_full 的 scrim 必须是 0 到 0.85 之间的数值")
    return value


def image_align(slide: Slide) -> str:
    """读取 image_full 的文本对齐，缺省 left。"""
    align = str(slide.value("align", "left") or "left").strip()
    if align not in IMAGE_ALIGNS:
        raise ValueError("image_full 的 align 只能是 left 或 center")
    return align


@dataclass(frozen=True)
class ImageGridItem:
    path: str
    caption: str
    alt: str
    focus: str
    source: str = ""


@dataclass(frozen=True)
class ImageAnnotation:
    x: float
    y: float
    text: str
    label: str


def image_grid_items(slide: Slide, *, legacy_visual: bool = True) -> list[ImageGridItem]:
    """读取并校验 image_grid 的 images 列表。"""
    raw = slide.value("images")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 6:
        raise ValueError("image_grid 的 images 需要 2 至 6 项")
    items: list[ImageGridItem] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"image_grid 第 {index} 张图片必须是 mapping")
        path = item.get("path")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(f"image_grid 第 {index} 张图片需要非空 path")
        if legacy_visual:
            focus = str(item.get("focus", "center") or "center").strip()
            if focus not in IMAGE_FOCUSES:
                raise ValueError(f"image_grid 第 {index} 张图片 focus 非法：{focus}")
        else:
            focus = "center"
        caption = item.get("caption", "")
        alt = item.get("alt", "")
        source = item.get("source", "")
        if caption is not None and not isinstance(caption, str):
            raise ValueError(f"image_grid 第 {index} 张图片 caption 必须是字符串")
        if alt is not None and not isinstance(alt, str):
            raise ValueError(f"image_grid 第 {index} 张图片 alt 必须是字符串")
        if source is not None and not isinstance(source, str):
            raise ValueError(f"image_grid 第 {index} 张图片 source 必须是字符串")
        items.append(
            ImageGridItem(
                path=path.strip(),
                caption=(caption or "").strip(),
                alt=(alt or "").strip(),
                focus=focus,
                source=(source or "").strip(),
            )
        )
    return items


def image_grid_columns(slide: Slide, items: list[ImageGridItem] | None = None) -> int:
    """读取 image_grid 列数：缺省 4 张及以内为 2 列，否则 3 列。"""
    raw = slide.value("columns")
    if raw is None:
        count = len(items) if items is not None else len(image_grid_items(slide))
        return 2 if count <= 4 else 3
    if isinstance(raw, bool) or not isinstance(raw, int) or raw not in {2, 3}:
        raise ValueError("image_grid 的 columns 只能是 2 或 3")
    return raw



def image_annotations(slide: Slide) -> list[ImageAnnotation]:
    """读取并校验 image_annotate 的 annotations 列表。"""
    raw = slide.value("annotations")
    if not isinstance(raw, list) or not 1 <= len(raw) <= 5:
        raise ValueError("image_annotate 的 annotations 需要 1 至 5 项")
    items: list[ImageAnnotation] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"image_annotate 第 {index} 个标注必须是 mapping")
        for axis in ("x", "y"):
            value = item.get(axis)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"image_annotate 第 {index} 个标注的 {axis} 必须是 0 到 1 之间的数值")
            number = float(value)
            if not math.isfinite(number) or not 0.0 <= number <= 1.0:
                raise ValueError(f"image_annotate 第 {index} 个标注的 {axis} 必须是 0 到 1 之间的数值")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"image_annotate 第 {index} 个标注需要非空 text")
        label_raw = item.get("label")
        if label_raw is None or (isinstance(label_raw, str) and not label_raw.strip()):
            label = str(index)
        elif isinstance(label_raw, bool):
            raise ValueError(f"image_annotate 第 {index} 个标注 label 非法")
        else:
            label = str(label_raw).strip()
        items.append(
            ImageAnnotation(
                x=float(item["x"]),
                y=float(item["y"]),
                text=text.strip(),
                label=label,
            )
        )
    return items


def parse_process_steps(body: str) -> list[tuple[str, str]]:
    """把 process 正文解析为 (步骤标题, 一行说明) 列表。"""
    return [(heading.strip(), note.strip()) for heading, note in parse_sections(body)]


def parse_metrics_items(body: str) -> list[tuple[str, str, str]]:
    """把 metrics 正文解析为 (数值, 标签, 可选说明) 列表；说明可用续行换行。"""
    items: list[tuple[str, str, str]] = []
    for line in body.splitlines():
        if not line.strip():
            continue
        match = re.match(r"^\s*-\s+(.*)$", line)
        if not match:
            if not items:
                raise ValueError("metrics 正文必须以 `- 数值 | 标签 | 可选说明` 开头")
            value, label, note = items[-1]
            continuation = line.strip()
            items[-1] = (value, label, f"{note}\n{continuation}" if note else continuation)
            continue
        parts = [part.strip() for part in match.group(1).split("|")]
        if len(parts) not in (2, 3):
            raise ValueError("metrics 每行需要 2 或 3 列：数值 | 标签 | 可选说明")
        value, label = parts[0], parts[1]
        note = parts[2] if len(parts) == 3 else ""
        if not value or not label:
            raise ValueError("metrics 每条需要非空数值和标签")
        items.append((value, label, note))
    return items


def two_column_settings(slide: Slide) -> tuple[float, str]:
    """读取 two_column 的左栏比例与 variant，缺省 50:50 与 plain。"""
    raw = slide.value("ratio", "50:50")
    if raw is None:
        raw = "50:50"
    if not isinstance(raw, str):
        raise ValueError("two_column 的 ratio 必须写成 左:右，例如 60:40")
    parts = raw.strip().split(":")
    if len(parts) != 2:
        raise ValueError("two_column 的 ratio 必须写成 左:右，例如 60:40")
    try:
        left = float(parts[0])
        right = float(parts[1])
    except ValueError as exc:
        raise ValueError("two_column 的 ratio 两栏都必须是数值") from exc
    if (
        not math.isfinite(left)
        or not math.isfinite(right)
        or abs(left + right - 100.0) > 0.01
        or not 30.0 <= left <= 70.0
    ):
        raise ValueError("two_column 的 ratio 必须位于 30:70 至 70:30 之间且两栏合计 100")
    variant = str(slide.value("variant", "plain") or "plain").strip()
    if variant not in {"plain", "panel"}:
        raise ValueError("two_column 的 variant 只能是 plain 或 panel")
    return left, variant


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


def parse_slide(path: Path, index: int, *, legacy_visual: bool = True) -> Slide:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SlideError(path, f"无法读取：{exc}") from exc

    match = FRONTMATTER_RE.match(text)
    if not match:
        raise SlideError(path, "缺少 YAML frontmatter（文件需以 --- 开始和结束）")
    try:
        meta = yaml.load(match.group(1), Loader=_FrontmatterLoader) or {}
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
    _validate_slide(slide, legacy_visual=legacy_visual)
    return slide


def _validate_slide(slide: Slide, *, legacy_visual: bool = True) -> None:
    path, t = slide.path, slide.type
    for key in ("hidden", "dark"):
        if key in slide.meta and not isinstance(slide.meta[key], bool):
            raise SlideError(path, f"{key} 字段必须是 true 或 false")
    if slide.dark and t != "section":
        raise SlideError(path, "dark 只适用于 type section")
    if t in {
        "title",
        "section",
        "bullets",
        "statement",
        "two_column",
        "table",
        "image_text",
        "image_grid",
        "image_annotate",
        "cards",
        "process",
        "metrics",
        "chart",
        "closing",
    }:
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
        if legacy_visual:
            try:
                two_column_settings(slide)
            except ValueError as exc:
                raise SlideError(path, str(exc)) from exc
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
            categories, _ = parse_chart_data(slide.body)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc
        if slide.value("highlight") is not None:
            highlight = str(slide.value("highlight"))
            if highlight not in categories:
                raise SlideError(path, f"highlight 类别 {highlight!r} 不在图表类别 {categories!r} 中")
    if t == "image":
        if not slide.value("image"):
            raise SlideError(path, "type image 需要 image 字段（相对工作区根的路径）")
        if legacy_visual:
            try:
                image_fit_focus(slide)
            except ValueError as exc:
                raise SlideError(path, str(exc)) from exc
    if t == "image_full":
        if not slide.value("image"):
            raise SlideError(path, "type image_full 需要 image 字段（相对工作区根的路径）")
        if legacy_visual:
            try:
                image_fit_focus(slide, default_fit="cover")
                image_scrim(slide)
                image_align(slide)
            except ValueError as exc:
                raise SlideError(path, str(exc)) from exc
    if t == "image_grid":
        try:
            items = image_grid_items(slide, legacy_visual=legacy_visual)
            if legacy_visual:
                image_grid_columns(slide, items)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc
    if t == "image_annotate":
        if not slide.value("image"):
            raise SlideError(path, "type image_annotate 需要 image 字段（相对工作区根的路径）")
        try:
            if legacy_visual:
                image_fit_focus(slide)
            image_annotations(slide)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc
    if t == "image_text":
        if not slide.value("image"):
            raise SlideError(path, "type image_text 需要 image 字段（相对工作区根的路径）")
        if legacy_visual:
            try:
                image_fit_focus(slide)
            except ValueError as exc:
                raise SlideError(path, str(exc)) from exc
            side = str(slide.value("image_side", "left") or "left").strip()
            if side not in {"left", "right"}:
                raise SlideError(path, "image_side 只能是 left 或 right")
            ratio = slide.value("image_ratio", 45)
            if (
                isinstance(ratio, bool)
                or not isinstance(ratio, (int, float))
                or not 35 <= float(ratio) <= 55
            ):
                raise SlideError(path, "image_ratio 必须是 35 到 55 之间的数值")
        if not parse_bullets(slide.body):
            raise SlideError(path, "type image_text 的正文需要至少一条要点")
    if t == "cards":
        if legacy_visual:
            columns = slide.value("columns", 3)
            if isinstance(columns, bool) or not isinstance(columns, int) or columns not in {2, 3, 4}:
                raise SlideError(path, "cards 的 columns 只能是 2、3 或 4")
    if t == "process":
        if legacy_visual:
            direction = process_direction(slide)
            if direction not in {"horizontal", "vertical"}:
                raise SlideError(path, "process 的 direction 只能是 horizontal 或 vertical")
    if t == "metrics":
        try:
            parse_metrics_items(slide.body)
        except ValueError as exc:
            raise SlideError(path, str(exc)) from exc


def iter_slide_files(workspace: Workspace) -> list[Path]:
    if not workspace.slides_dir.is_dir():
        raise DeckError(f"{workspace.slides_dir} 不存在")
    return sorted(workspace.slides_dir.glob("*.md"))


def load_slides(workspace: Workspace) -> list[Slide]:
    files = iter_slide_files(workspace)
    if not files:
        raise DeckError("slides/ 下没有 .md 文件")
    legacy_visual = not is_visual_v1(workspace.theme)
    return [
        parse_slide(path, index, legacy_visual=legacy_visual)
        for index, path in enumerate(files)
    ]
