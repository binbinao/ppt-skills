"""确定性 deck 检查：格式、内容占位、溢出、对比度、素材与节奏。"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .layout import Geometry, estimate_bullets_height, estimate_lines, estimate_paragraph_height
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

    sizes = theme.get("sizes", {})
    minimum = workspace.config.min_font_pt
    for key in ("body", "column", "subtitle"):
        value = sizes.get(key)
        if not isinstance(value, (int, float)) or value < minimum:
            issues.append(
                Issue("error", "small-font", f"sizes.{key}={value!r} 小于 min_font_pt={minimum}")
            )


def _check_slide(slide: Slide, workspace: Workspace, geometry: Geometry, issues: list[Issue]) -> None:
    rel = slide.rel_path
    theme = workspace.theme
    colors = theme.get("colors", {})
    sizes = theme.get("sizes", {})
    config = workspace.config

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

    if slide.title:
        title_lines = estimate_lines(slide.title, geometry.content_w, float(sizes["title"]))
        if title_lines > 2:
            issues.append(Issue("error", "title-overflow", f"标题估算 {title_lines} 行，最多 2 行", rel))

    if slide.type == "bullets":
        items = parse_bullets(slide.body)
        estimated = estimate_bullets_height(items, geometry.content_w, float(sizes["body"]))
        if estimated > geometry.content_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"要点估算高度 {estimated:.2f}in，超过内容区 {geometry.content_h:.2f}in",
                    rel,
                )
            )

    elif slide.type == "statement":
        estimated = estimate_paragraph_height(
            slide.title, geometry.content_w, float(sizes["statement"]), line_factor=1.25
        )
        if estimated > 3.6:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"statement 估算高度 {estimated:.2f}in，超过 3.6in",
                    rel,
                )
            )

    elif slide.type == "quote":
        quote_text = str(slide.value("quote") or slide.title)
        estimated = estimate_paragraph_height(
            quote_text, geometry.content_w - 0.4, float(sizes["statement"]), line_factor=1.3
        )
        if estimated > 3.4:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"quote 估算高度 {estimated:.2f}in，超过 3.4in",
                    rel,
                )
            )

    elif slide.type == "two_column":
        available = geometry.content_h - 0.8
        for heading, body in parse_sections(slide.body):
            items = parse_bullets(body)
            estimated = estimate_bullets_height(items, geometry.column_w, float(sizes["column"]))
            if estimated > available + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"分栏「{heading}」要点估算高度 {estimated:.2f}in，超过 {available:.2f}in",
                        rel,
                    )
                )

    elif slide.type == "table":
        rows = parse_table(slide.body)
        max_rows = 7
        if len(rows) > max_rows:
            issues.append(
                Issue(
                    "error",
                    "table-too-dense",
                    f"表格共 {len(rows)} 行（含表头），最多 {max_rows} 行",
                    rel,
                )
            )
        for cell in (cell for row in rows for cell in row):
            if len(cell) > 40:
                issues.append(Issue("warning", "table-cell-long", f"单元格过长（{len(cell)} 字）：{cell[:24]}...", rel))
                break

    elif slide.type == "image":
        image_path = Path(str(slide.value("image")))
        resolved = image_path if image_path.is_absolute() else workspace.root / image_path
        if not resolved.exists():
            issues.append(Issue("error", "missing-image", f"图片不存在：{slide.value('image')}", rel))

    elif slide.type == "big_number":
        value_text = str(slide.value("value"))
        if len(value_text) > 12:
            issues.append(Issue("warning", "metric-too-long", f"指标值较长（{len(value_text)} 字符）：{value_text}", rel))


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
