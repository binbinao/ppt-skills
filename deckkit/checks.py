"""确定性 deck 检查：格式、内容占位、溢出、对比度、素材与节奏。"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .layout import (
    Geometry,
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_paragraph_height,
    estimate_table_layout,
    visual_footer_height,
    visual_footer_text,
)
from .model import (
    CONTENT_TYPES,
    DeckError,
    Slide,
    SlideError,
    Workspace,
    iter_slide_files,
    load_workspace,
    parse_bullets,
    parse_sections,
    parse_slide,
    parse_table,
    table_font_size,
)

PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|待补|待定|待确认|\{\{[^{}]*\}\}|lorem ipsum", re.I)
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


@dataclass
class Issue:
    severity: str
    code: str
    message: str
    path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def geometry_from_theme(theme: dict[str, Any]) -> Geometry:
    size = theme.get("slide_size", {})
    return Geometry(
        slide_w=float(size.get("width", 13.333)),
        slide_h=float(size.get("height", 7.5)),
    )


def _parse_hex(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str) or not HEX_RE.match(value.strip()):
        return None
    raw = value.strip()[1:]
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def _linear(channel: int) -> float:
    value = channel / 255.0
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _iter_strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _iter_strings(item)


def _check_theme(workspace: Workspace, issues: list[Issue]) -> None:
    theme = workspace.theme
    colors = theme.get("colors", {})
    parsed: dict[str, tuple[int, int, int]] = {}
    for key in ("background", "surface", "text", "muted", "accent", "on_accent"):
        value = colors.get(key)
        rgb = _parse_hex(value)
        if rgb is None:
            issues.append(Issue("error", "invalid-color", f"theme colors.{key} 需要 #RRGGBB，得到 {value!r}"))
        else:
            parsed[key] = rgb

    if len(parsed) == 6:
        pairs = [
            ("text", "background", 4.5),
            ("muted", "background", 4.5),
            ("on_accent", "accent", 4.5),
            ("accent", "background", 3.0),
        ]
        for fg_key, bg_key, minimum in pairs:
            ratio = contrast_ratio(parsed[fg_key], parsed[bg_key])
            if ratio < minimum:
                issues.append(
                    Issue(
                        "error",
                        "low-contrast",
                        f"colors.{fg_key} 与 colors.{bg_key} 对比度 {ratio:.2f}:1，低于 {minimum}:1",
                    )
                )

    fonts = theme.get("fonts", {})
    for key in ("heading", "body"):
        value = fonts.get(key)
        if not isinstance(value, str) or not value.strip():
            issues.append(
                Issue("error", "invalid-font", f"theme fonts.{key} 必须是非空字符串，得到 {value!r}")
            )

    sizes = theme.get("sizes", {})
    minimum = workspace.config.min_font_pt
    size_keys = ["body", "column", "subtitle"]
    if "table" in sizes:
        size_keys.append("table")
    for key in size_keys:
        value = sizes.get(key)
        if not isinstance(value, (int, float)) or value < minimum:
            issues.append(
                Issue("error", "small-font", f"sizes.{key}={value!r} 小于 min_font_pt={minimum}")
            )


def _check_slide(slide: Slide, workspace: Workspace, geometry: Geometry, issues: list[Issue]) -> None:
    rel = slide.rel_path
    theme = workspace.theme
    sizes = theme.get("sizes", {})
    config = workspace.config

    def check_title(
        text: str,
        width: float,
        font_pt: float,
        height: float,
        line_factor: float = 1.05,
    ) -> None:
        if not text:
            return
        lines = estimate_lines(text, width, font_pt)
        estimated = estimate_paragraph_height(text, width, font_pt, line_factor=line_factor)
        if config.max_title_lines is not None and lines > config.max_title_lines:
            issues.append(
                Issue(
                    "error",
                    "title-overflow",
                    f"标题估算 {lines} 行，超过上限 {config.max_title_lines} 行",
                    rel,
                )
            )
        elif estimated > height + 0.05:
            issues.append(
                Issue(
                    "error",
                    "title-overflow",
                    f"标题估算高度 {estimated:.2f}in，超过标题区 {height:.2f}in",
                    rel,
                )
            )

    def check_text(
        label: str,
        text: str,
        width: float,
        font_pt: float,
        height: float,
        line_factor: float = 1.35,
    ) -> None:
        if not text.strip():
            return
        estimated = estimate_paragraph_height(text, width, font_pt, line_factor=line_factor)
        if estimated > height + 0.05:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"{label}估算高度 {estimated:.2f}in，超过区域 {height:.2f}in",
                    rel,
                )
            )

    def check_bullet_count(items: list[tuple[int, str]]) -> None:
        if config.max_bullets is not None and len(items) > config.max_bullets:
            issues.append(
                Issue(
                    "error",
                    "too-many-bullets",
                    f"列表项 {len(items)} 条，超过上限 {config.max_bullets}",
                    rel,
                )
            )

    if config.require_notes and not slide.notes.strip():
        issues.append(Issue("error", "missing-notes", "需要 speaker notes（frontmatter notes）", rel))

    placeholder_text = " ".join([*_iter_strings(slide.meta), slide.body])
    placeholder = PLACEHOLDER_RE.search(placeholder_text)
    if placeholder:
        issues.append(Issue("error", "placeholder", f"发现未完成占位内容 {placeholder.group(0)!r}", rel))

    if slide.type in CONTENT_TYPES and not slide.claim.strip():
        issues.append(
            Issue("error", "missing-claim", "内容页需要在 frontmatter 写 claim（这一页要让听众记住的断言）", rel)
        )

    title_size = float(sizes["title"])
    section_size = float(sizes["section"])
    statement_size = float(sizes["statement"])
    body_size = float(sizes["body"])
    column_size = float(sizes["column"])
    subtitle_size = float(sizes["subtitle"])
    label_size = float(sizes["label"])
    small_size = float(sizes["small"])
    metric_size = float(sizes["metric"])

    if slide.type == "title":
        check_title(slide.title, geometry.content_w - 0.2, section_size, 1.9)
        check_text("副标题", slide.subtitle, geometry.content_w - 0.2, subtitle_size, 0.9)
        return

    if slide.type == "section":
        check_title(slide.title, geometry.content_w, section_size, 1.6)
        check_text("副标题", slide.subtitle, geometry.content_w, subtitle_size, 0.8)
        return

    if slide.type == "closing":
        check_title(slide.title, geometry.content_w, section_size, 1.8, line_factor=1.1)
        check_text("结束页正文", slide.body, geometry.content_w, subtitle_size, 1.4)
        return

    if slide.type == "statement":
        if slide.title:
            check_text("statement", slide.title, geometry.content_w, statement_size, 3.6, line_factor=1.2)
        check_text("补充说明", slide.body, geometry.content_w, body_size, 1.2)
        return

    if slide.type == "big_number":
        header_text = slide.title or str(slide.value("label") or "")
        check_title(header_text, geometry.content_w, title_size, geometry.title_h)
        value_text = str(slide.value("value"))
        check_text("指标值", value_text, geometry.content_w, metric_size, 1.7, line_factor=1.05)
        label_text = str(slide.value("label") or slide.title or "")
        check_text("指标标签", label_text, geometry.content_w, label_size, 0.9)
        check_text("指标说明", slide.body, geometry.content_w, body_size, 1.4)
        if len(value_text) > 12:
            issues.append(Issue("warning", "metric-too-long", f"指标值较长（{len(value_text)} 字符）：{value_text}", rel))
        return

    if slide.type == "quote":
        header_text = slide.title or "引述"
        check_title(header_text, geometry.content_w, title_size, geometry.title_h)
        quote_text = str(slide.value("quote") or slide.title)
        check_text("quote", quote_text, geometry.content_w - 0.4, statement_size, 3.4, line_factor=1.3)
        attribution = str(slide.value("attribution", "") or "")
        if attribution:
            check_text("引述署名", f"- {attribution}", geometry.content_w - 0.4, body_size, 0.5)
        return

    if slide.type == "chart":
        check_title(slide.title, geometry.content_w, title_size, geometry.title_h)
        footer = visual_footer_text(
            str(slide.value("caption", "") or ""),
            str(slide.value("source", "") or ""),
        )
        check_text("视觉说明", footer, geometry.content_w, small_size, 0.42, line_factor=1.15)
        return

    if slide.type == "image":
        if slide.title:
            check_title(slide.title, geometry.content_w, title_size, geometry.title_h)
        image_path = Path(str(slide.value("image")))
        resolved = image_path if image_path.is_absolute() else workspace.root / image_path
        if not resolved.exists():
            issues.append(Issue("error", "missing-image", f"图片不存在：{slide.value('image')}", rel))
        caption = str(slide.value("caption", "") or "")
        check_text("图片说明", caption, geometry.content_w, small_size, 0.42, line_factor=1.15)
        return

    check_title(slide.title, geometry.content_w, title_size, geometry.title_h)

    if slide.type == "bullets":
        items = parse_bullets(slide.body)
        check_bullet_count(items)
        estimated = estimate_bullets_height(items, geometry.content_w, body_size)
        if estimated > geometry.content_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"要点估算高度 {estimated:.2f}in，超过内容区 {geometry.content_h:.2f}in",
                    rel,
                )
            )

    elif slide.type == "two_column":
        sections = parse_sections(slide.body)
        all_items: list[tuple[int, str]] = []
        available = geometry.content_h - 0.65
        for heading, body in sections:
            check_text(f"分栏标题「{heading}」", heading, geometry.column_w, subtitle_size, 0.55, line_factor=1.15)
            items = parse_bullets(body)
            all_items.extend(items)
            estimated = estimate_bullets_height(items, geometry.column_w, column_size)
            if estimated > available + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"分栏「{heading}」要点估算高度 {estimated:.2f}in，超过 {available:.2f}in",
                        rel,
                    )
                )
        check_bullet_count(all_items)

    elif slide.type == "table":
        rows = parse_table(slide.body)
        if config.max_table_rows is not None and len(rows) > config.max_table_rows:
            issues.append(
                Issue(
                    "error",
                    "table-too-dense",
                    f"表格共 {len(rows)} 行（含表头），最多 {config.max_table_rows} 行",
                    rel,
                )
            )
        if config.max_table_cell_chars is not None:
            for cell in (cell for row in rows for cell in row):
                units = char_units(cell)
                if units > config.max_table_cell_chars:
                    issues.append(
                        Issue(
                            "warning",
                            "table-cell-long",
                            f"单元格宽度估算 {units:.1f}，超过 {config.max_table_cell_chars}：{cell[:24]}...",
                            rel,
                        )
                    )
                    break
        footer = visual_footer_text(
            str(slide.value("caption", "") or ""),
            str(slide.value("source", "") or ""),
        )
        check_text("视觉说明", footer, geometry.content_w, small_size, 0.42, line_factor=1.15)
        available_h = geometry.content_h - visual_footer_height(footer)
        table_layout = estimate_table_layout(rows, geometry.content_w, table_font_size(theme), available_h)
        if table_layout.total_height > available_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "table-overflow",
                    f"表格估算高度 {table_layout.total_height:.2f}in，超过可用内容区 {available_h:.2f}in",
                    rel,
                )
            )


def check_workspace(workspace: Workspace) -> list[Issue]:
    issues: list[Issue] = []
    _check_theme(workspace, issues)
    geometry = geometry_from_theme(workspace.theme)

    try:
        files = iter_slide_files(workspace)
    except DeckError as exc:
        issues.append(Issue("error", "missing-slides", str(exc)))
        return issues
    if not files:
        issues.append(Issue("error", "missing-slides", "slides/ 下没有 .md 文件"))
        return issues

    slides: list[Slide] = []
    for index, path in enumerate(files):
        try:
            slide = parse_slide(path, index)
        except SlideError as exc:
            issues.append(Issue("error", "parse-error", exc.message, f"slides/{path.name}"))
            continue
        slides.append(slide)

    effective_max = workspace.config.max_slides
    if effective_max is None and workspace.config.duration_min:
        effective_max = math.ceil(float(workspace.config.duration_min) * 2)
    if effective_max is not None and len(files) > int(effective_max):
        reason = "max_slides" if workspace.config.max_slides is not None else "duration_min * 2"
        issues.append(
            Issue(
                "error",
                "too-many-slides",
                f"共 {len(files)} 页，超过上限 {int(effective_max)}（来自 {reason}）",
            )
        )

    for slide in slides:
        _check_slide(slide, workspace, geometry, issues)
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(issue.severity == "error" for issue in issues)


def check_root(root: str | Path = ".") -> tuple[list[Issue], Workspace]:
    workspace = load_workspace(root)
    return check_workspace(workspace), workspace
