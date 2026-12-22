"""确定性 deck 检查：格式、内容占位、溢出、对比度、素材与节奏。"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from .credits import CREDITS_REL, CreditsError, load_credits, validate_manifest
from .images import SUPPORTED_FORMATS, ImageError, inspect_image, sha256_file
from .layout import (
    CARD_HEADING_GAP,
    FULL_CLAIM_H,
    FULL_TITLE_H,
    GRID_CAPTION_H,
    GRID_CAPTION_GAP,
    IMAGE_HEADER_CLAIM_H,
    IMAGE_HEADER_TITLE_H,
    IMAGE_TEXT_IMAGE_H,
    PROCESS_DOT_D,
    PROCESS_DOT_GAP,
    PROCESS_HEADING_GAP,
    VISUAL_FOOTER_GAP,
    VISUAL_FOOTER_H,
    Geometry,
    annotate_item_height,
    annotate_layout,
    annotate_legend_height,
    card_grid_layout,
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_paragraph_height,
    estimate_table_layout,
    fit_metric_value_font,
    geometry_from_theme,
    image_grid_layout,
    image_placement,
    image_text_placement,
    metrics_layout,
    process_layout,
    single_image_layout,
    split_layout,
    visual_footer_height,
    visual_footer_text,
)
from .model import (
    CONTENT_TYPES,
    DeckError,
    Slide,
    SlideError,
    Workspace,
    card_columns,
    image_annotations,
    image_fit_focus,
    image_grid_columns,
    image_grid_items,
    image_text_settings,
    is_bullet_body,
    iter_slide_files,
    load_workspace,
    parse_bullets,
    parse_metrics_items,
    parse_process_steps,
    parse_sections,
    parse_slide,
    parse_table,
    process_direction,
    table_font_size,
    two_column_settings,
)

PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|待补|待定|待确认|\{\{[^{}]*\}\}|lorem ipsum", re.I)
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

LOW_DENSITY_TYPES = {"section", "statement", "quote", "big_number"}
LOW_DENSITY_EXCLUDED_TYPES = {"title", "closing"}
TEXT_PAGE_TYPES = {"bullets", "two_column"}
HARD_VISUAL_TYPES = {
    "chart",
    "table",
    "image",
    "image_text",
    "image_full",
    "image_grid",
    "image_annotate",
    "cards",
    "process",
    "metrics",
}


def _check_credits(workspace: Workspace, issues: list[Issue]) -> dict[str, dict[str, Any]] | None:
    """检查 CREDITS manifest；文件不存在时返回 None，调用方按 legacy 警告。"""
    path = Path(workspace.root) / CREDITS_REL
    if not path.exists():
        return None
    try:
        manifest = load_credits(workspace.root)
    except CreditsError as exc:
        issues.append(Issue("error", exc.code, str(exc), CREDITS_REL))
        return {}
    entries: dict[str, dict[str, Any]] = {}
    for entry in manifest.get("assets", []):
        asset = entry.get("asset")
        if isinstance(asset, str) and asset not in entries:
            entries[asset] = entry
    for credit_issue in validate_manifest(manifest):
        issues.append(
            Issue(
                "error",
                credit_issue.code,
                credit_issue.message,
                credit_issue.asset or CREDITS_REL,
            )
        )
    for asset in entries:
        resolved = Path(workspace.root) / asset
        if not resolved.exists():
            issues.append(
                Issue(
                    "warning",
                    "credit-missing-asset",
                    f"CREDITS 记录的图片不存在：{asset}",
                    CREDITS_REL,
                )
            )
    return entries


def _asset_key(raw: str, workspace: Workspace) -> str:
    candidate = Path(raw)
    if candidate.is_absolute():
        try:
            candidate = candidate.relative_to(Path(workspace.root))
        except ValueError:
            return raw
    text = candidate.as_posix()
    while text.startswith("./"):
        text = text[2:]
    return text


def _check_image_reference(
    raw: Any,
    slide: Slide,
    workspace: Workspace,
    issues: list[Issue],
    credits: dict[str, dict[str, Any]] | None,
    displayed_width: Callable[[int, int], float],
):
    raw_text = str(raw)
    rel = slide.rel_path
    image_path = Path(raw_text)
    resolved = image_path if image_path.is_absolute() else workspace.root / image_path
    if not resolved.exists():
        issues.append(Issue("error", "missing-image", f"图片不存在：{raw_text}", rel))
        return None
    try:
        info = inspect_image(resolved)
        if info.format not in SUPPORTED_FORMATS:
            raise ImageError(f"不支持的图片格式：{info.format}")
    except ImageError as exc:
        issues.append(
            Issue("error", "invalid-image", f"图片无法识别或格式不受支持：{raw_text}（{exc}）", rel)
        )
        return None
    asset = _asset_key(raw_text, workspace)
    if credits is None:
        issues.append(
            Issue(
                "warning",
                "missing-credits",
                f"缺少 assets/CREDITS.md，无法核对图片出处：{raw_text}",
                rel,
            )
        )
    else:
        entry = credits.get(asset)
        if entry is None:
            issues.append(
                Issue("error", "missing-credit", f"CREDITS 缺少图片条目：{raw_text}", rel)
            )
        else:
            expected = entry.get("sha256")
            if isinstance(expected, str) and expected.strip():
                actual = sha256_file(resolved)
                if actual.lower() != expected.strip().lower():
                    issues.append(
                        Issue(
                            "error",
                            "asset-hash-mismatch",
                            f"图片 {raw_text} 的 sha256 与 CREDITS 不一致",
                            rel,
                        )
                    )
    pixel_w = info.width
    pixel_h = info.height
    if info.exif_orientation in {5, 6, 7, 8}:
        pixel_w, pixel_h = info.height, info.width
    displayed_w = displayed_width(pixel_w, pixel_h)
    required = displayed_w * 96 * 2
    if pixel_w + 1e-6 < required:
        issues.append(
            Issue(
                "warning",
                "low-resolution-image",
                f"图片 {raw_text} 宽 {pixel_w}px，低于 2x 显示所需 {required:.0f}px",
                rel,
            )
        )
    return info


def _image_alt_caption(slide: Slide) -> tuple[str, str]:
    alt = str(slide.value("alt", "") or "").strip()
    caption = str(slide.value("caption", "") or "")
    return alt, caption


def _image_footer(slide: Slide) -> str:
    caption = str(slide.value("caption", "") or "")
    return visual_footer_text(caption, str(slide.value("source", "") or ""))


def _check_image_alt_caption(
    slide: Slide,
    kind: str,
    issues: list[Issue],
    rel: str | None,
) -> tuple[str, str]:
    alt, caption = _image_alt_caption(slide)
    if not alt:
        issues.append(Issue("warning", "missing-alt", f"{kind} 建议提供 alt 替代文本", rel))
    if not caption.strip():
        issues.append(Issue("warning", "missing-caption", f"{kind} 建议提供 caption 图片说明", rel))
    return alt, caption


@dataclass
class Issue:
    severity: str
    code: str
    message: str
    path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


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
    color_keys = (
        "background",
        "surface",
        "text",
        "muted",
        "accent",
        "on_accent",
        "scrim",
        "on_scrim",
        "border",
    )
    for key in color_keys:
        value = colors.get(key)
        rgb = _parse_hex(value)
        if rgb is None:
            issues.append(Issue("error", "invalid-color", f"theme colors.{key} 需要 #RRGGBB，得到 {value!r}"))
        else:
            parsed[key] = rgb

    if len(parsed) == len(color_keys):
        pairs = [
            ("text", "background", 4.5),
            ("muted", "background", 4.5),
            ("on_accent", "accent", 4.5),
            ("accent", "background", 3.0),
            ("on_scrim", "scrim", 4.5),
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

    layout = theme.get("layout", {})
    if not isinstance(layout, dict):
        issues.append(Issue("error", "invalid-layout", f"theme layout 必须是 mapping，得到 {layout!r}"))
    else:
        for key, allow_zero in (
            ("margin_x", False),
            ("gap", False),
            ("card_gap", True),
            ("card_padding", False),
            ("card_radius", True),
        ):
            value = layout.get(key)
            valid = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(float(value))
                and (float(value) >= 0 if allow_zero else float(value) > 0)
            )
            if not valid:
                expected = "非负数" if allow_zero else "正数"
                issues.append(
                    Issue("error", "invalid-layout", f"theme layout.{key} 必须是{expected}，得到 {value!r}")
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


def _check_slide(
    slide: Slide,
    workspace: Workspace,
    geometry: Geometry,
    issues: list[Issue],
    credits: dict[str, dict[str, Any]] | None = None,
) -> None:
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

    def check_short_bullets(items: list[tuple[int, str]]) -> None:
        if config.min_bullet_chars is None:
            return
        for _, text in items:
            units = char_units(text)
            if units < config.min_bullet_chars:
                issues.append(
                    Issue(
                        "warning",
                        "short-bullet",
                        f"要点宽度估算 {units:.1f}，短于 min_bullet_chars={config.min_bullet_chars:g}：{text}",
                        rel,
                    )
                )
                break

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
        footer = _image_footer(slide)
        footer_h = visual_footer_height(footer)
        fit, focus = image_fit_focus(slide)

        def image_width(pixel_w: int, pixel_h: int) -> float:
            placement, _ = single_image_layout(
                geometry,
                pixel_w,
                pixel_h,
                has_header=bool(slide.title),
                footer_h=footer_h,
                fit=fit,
                focus=focus,
            )
            return placement.width

        _check_image_reference(
            slide.value("image"), slide, workspace, issues, credits, image_width
        )
        _check_image_alt_caption(slide, "image", issues, rel)
        check_text("图片说明", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    if slide.type == "image_full":
        if slide.title:
            check_title(slide.title, geometry.content_w, title_size, FULL_TITLE_H, line_factor=1.05)
        check_text("claim", slide.claim, geometry.content_w, statement_size, FULL_CLAIM_H, line_factor=1.2)

        def full_width(pixel_w: int, pixel_h: int) -> float:
            return image_placement(
                0.0,
                0.0,
                geometry.slide_w,
                geometry.slide_h,
                pixel_w,
                pixel_h,
                fit="cover",
            ).width

        _check_image_reference(
            slide.value("image"), slide, workspace, issues, credits, full_width
        )
        _check_image_alt_caption(slide, "image_full", issues, rel)
        footer = _image_footer(slide)
        check_text("图片说明", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    if slide.type == "image_grid":
        check_title(slide.title, geometry.content_w, title_size, IMAGE_HEADER_TITLE_H, line_factor=1.0)
        check_text("claim", slide.claim, geometry.content_w, subtitle_size, IMAGE_HEADER_CLAIM_H, line_factor=1.15)
        items = image_grid_items(slide)
        columns = image_grid_columns(slide, items)
        footer = visual_footer_text("", str(slide.value("source", "") or ""))
        footer_h = visual_footer_height(footer)
        layout = image_grid_layout(
            geometry,
            len(items),
            columns,
            footer_h,
            has_captions=any(item.caption for item in items),
        )
        if layout.row_h < 0.6 or layout.image_h < 0.4:
            issues.append(
                Issue(
                    "error",
                    "grid-overflow",
                    f"image_grid 单元格高度不足（行高 {layout.row_h:.2f}in，图片区 {layout.image_h:.2f}in）",
                    rel,
                )
            )
        if not any(item.caption for item in items):
            issues.append(Issue("warning", "missing-caption", "image_grid 建议为图片提供 caption", rel))

        def grid_width(pixel_w: int, pixel_h: int) -> float:
            return image_placement(
                0.0,
                0.0,
                layout.cell_w,
                layout.image_h,
                pixel_w,
                pixel_h,
                fit="cover",
            ).width

        for index, item in enumerate(items, start=1):
            _check_image_reference(
                item.path, slide, workspace, issues, credits, grid_width
            )
            if not item.alt:
                issues.append(
                    Issue("warning", "missing-alt", f"image_grid 第 {index} 张图片建议提供 alt 替代文本", rel)
                )
            if item.caption:
                check_text(
                    f"第 {index} 张图片说明",
                    item.caption,
                    layout.cell_w,
                    small_size,
                    GRID_CAPTION_H,
                    line_factor=1.15,
                )
        check_text("视觉来源", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    if slide.type == "image_annotate":
        check_title(slide.title, geometry.content_w, title_size, IMAGE_HEADER_TITLE_H, line_factor=1.0)
        check_text("claim", slide.claim, geometry.content_w, subtitle_size, IMAGE_HEADER_CLAIM_H, line_factor=1.15)
        footer = _image_footer(slide)
        footer_h = visual_footer_height(footer)
        layout = annotate_layout(geometry, footer_h)
        fit, focus = image_fit_focus(slide)

        def annotate_width(pixel_w: int, pixel_h: int) -> float:
            return image_placement(
                0.0,
                0.0,
                layout.split.first_w,
                layout.available_h,
                pixel_w,
                pixel_h,
                fit=fit,
                focus=focus,
            ).width

        _check_image_reference(
            slide.value("image"), slide, workspace, issues, credits, annotate_width
        )
        _check_image_alt_caption(slide, "image_annotate", issues, rel)
        annotations = image_annotations(slide)
        texts = [item.text for item in annotations]
        legend_h = annotate_legend_height(texts, layout.text_width, body_size, layout.item_gap)
        too_long = any(estimate_lines(text, layout.text_width, body_size) > 2 for text in texts)
        if too_long or legend_h > layout.available_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"image_annotate 标注图例估算高度 {legend_h:.2f}in，超过可用区 {layout.available_h:.2f}in",
                    rel,
                )
            )
        check_text("视觉说明", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    check_title(slide.title, geometry.content_w, title_size, geometry.title_h)

    if slide.type == "image_text":
        side, ratio = image_text_settings(slide)
        left_ratio = ratio if side == "left" else 100 - ratio
        split = split_layout(geometry, left_ratio)
        if side == "left":
            image_x, image_w = split.first_x, split.first_w
            text_w = split.second_w
        else:
            image_x, image_w = split.second_x, split.second_w
            text_w = split.first_w
        footer = _image_footer(slide)
        caption_h = VISUAL_FOOTER_H if footer else 0.0
        caption_gap = VISUAL_FOOTER_GAP if footer else 0.0
        fit, focus = image_fit_focus(slide)

        def image_text_width(pixel_w: int, pixel_h: int) -> float:
            placement, _ = image_text_placement(
                geometry,
                image_x,
                image_w,
                pixel_w,
                pixel_h,
                caption_h=caption_h,
                caption_gap=caption_gap,
                fit=fit,
                focus=focus,
            )
            return placement.width

        _check_image_reference(
            slide.value("image"), slide, workspace, issues, credits, image_text_width
        )
        _check_image_alt_caption(slide, "image_text", issues, rel)
        check_text("图片说明", footer, image_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        items = parse_bullets(slide.body)
        cap = 4 if config.max_bullets is None else min(4, config.max_bullets)
        if len(items) > cap:
            issues.append(
                Issue(
                    "error",
                    "too-many-bullets",
                    f"image_text 列表项 {len(items)} 条，超过上限 {cap}",
                    rel,
                )
            )
        area_h = min(IMAGE_TEXT_IMAGE_H, geometry.content_h)
        estimated = estimate_bullets_height(items, text_w, body_size)
        if estimated > area_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "text-overflow",
                    f"image_text 要点估算高度 {estimated:.2f}in，超过文字栏 {area_h:.2f}in",
                    rel,
                )
            )
        return

    if slide.type == "cards":
        columns = card_columns(slide)
        sections = parse_sections(slide.body)
        if len(sections) != columns:
            issues.append(
                Issue(
                    "error",
                    "card-count-mismatch",
                    f"cards 需要 {columns} 个 ## 卡片，实际 {len(sections)} 个",
                    rel,
                )
            )
        layout = card_grid_layout(geometry, columns)
        for index, (heading, body) in enumerate(sections):
            heading = heading.strip()
            body = body.strip()
            if not heading or not body:
                issues.append(Issue("error", "empty-card", f"第 {index + 1} 个卡片需要标题和内容", rel))
            heading_h = 0.0
            if heading:
                if estimate_lines(heading, layout.inner_w, subtitle_size) > 1:
                    issues.append(
                        Issue(
                            "warning",
                            "card-title-long",
                            f"卡片标题估算超过 1 行：{heading}",
                            rel,
                        )
                    )
                heading_h = estimate_paragraph_height(
                    heading, layout.inner_w, subtitle_size, line_factor=1.15
                )
            if not body:
                continue
            if is_bullet_body(body):
                items = parse_bullets(body)
                if len(items) > 2:
                    issues.append(
                        Issue(
                            "error",
                            "too-many-bullets",
                            f"卡片「{heading or index + 1}」列表项 {len(items)} 条，最多 2 条",
                            rel,
                        )
                    )
                body_h = estimate_bullets_height(items, layout.inner_w, column_size, spacing_pt=4.0)
            else:
                body_h = estimate_paragraph_height(body, layout.inner_w, column_size)
            gap = CARD_HEADING_GAP if heading else 0.0
            total = heading_h + gap + body_h
            if total > layout.inner_h + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"卡片「{heading or index + 1}」估算高度 {total:.2f}in，超过内区 {layout.inner_h:.2f}in",
                        rel,
                    )
                )
        return

    if slide.type == "process":
        direction = process_direction(slide)
        steps = parse_process_steps(slide.body)
        if not 2 <= len(steps) <= 5:
            issues.append(
                Issue(
                    "error",
                    "step-count",
                    f"process 需要 2 至 5 个步骤，实际 {len(steps)} 个",
                    rel,
                )
            )
        layout = process_layout(geometry, len(steps), direction)
        process_note_size = max(body_size - 2, config.min_font_pt)
        for index, (heading, note) in enumerate(steps):
            heading = heading.strip()
            note = note.strip()
            if not heading or not note:
                issues.append(Issue("error", "empty-step", f"第 {index + 1} 个步骤需要标题和一行说明", rel))
                continue
            heading_h = estimate_paragraph_height(heading, layout.text_w, subtitle_size, line_factor=1.15)
            note_lines = estimate_lines(note, layout.text_w, process_note_size)
            note_h = estimate_paragraph_height(note, layout.text_w, process_note_size, line_factor=1.15)
            if note_lines > 2:
                issues.append(
                    Issue(
                        "warning",
                        "step-note-long",
                        f"步骤「{heading}」说明估算 {note_lines} 行，超过 2 行",
                        rel,
                    )
                )
            if direction == "vertical":
                needed = heading_h + PROCESS_HEADING_GAP + note_h
            else:
                needed = PROCESS_DOT_D + PROCESS_DOT_GAP + heading_h + PROCESS_HEADING_GAP + note_h
            if needed > layout.available_h + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"步骤「{heading}」估算高度 {needed:.2f}in，超过节点区 {layout.available_h:.2f}in",
                        rel,
                    )
                )
        return

    if slide.type == "metrics":
        items = parse_metrics_items(slide.body)
        caption = str(slide.value("caption", "") or "")
        source = str(slide.value("source", "") or "")
        if not source.strip():
            issues.append(Issue("warning", "missing-source", "metrics 建议提供 source 来源", rel))
        footer = visual_footer_text(caption, source)
        check_text("视觉说明", footer, geometry.content_w, small_size, 0.42, line_factor=1.15)
        if not 2 <= len(items) <= 4:
            issues.append(
                Issue(
                    "error",
                    "metric-count",
                    f"metrics 需要 2 至 4 个指标，实际 {len(items)} 个",
                    rel,
                )
            )
            return
        layout = metrics_layout(geometry, len(items), visual_footer_height(footer))
        for value, label, note in items:
            _, overflow = fit_metric_value_font(value, layout.inner_w, section_size, config.min_font_pt)
            if overflow:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"指标值「{value}」在最小字号 {config.min_font_pt}pt 下仍超出列宽 {layout.inner_w:.2f}in",
                        rel,
                    )
                )
            if len(value) > 12:
                issues.append(
                    Issue("warning", "metric-too-long", f"指标值较长（{len(value)} 字符）：{value}", rel)
                )
            check_text("指标标签", label, layout.inner_w, body_size, layout.label_h, line_factor=1.15)
            if note:
                check_text("指标说明", note, layout.inner_w, small_size, layout.note_h, line_factor=1.15)
        return

    if slide.type == "bullets":
        items = parse_bullets(slide.body)
        check_bullet_count(items)
        check_short_bullets(items)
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
        ratio, variant = two_column_settings(slide)
        if ratio == 50.0 and variant == "plain":
            widths = [geometry.column_w, geometry.column_w]
        else:
            split = split_layout(geometry, ratio)
            widths = [split.first_w, split.second_w]
        all_items: list[tuple[int, str]] = []
        for index, (heading, body) in enumerate(sections):
            col_w = widths[min(index, len(widths) - 1)]
            if variant == "panel":
                heading_w = max(col_w - 2 * geometry.card_padding, 0.1)
                body_w = heading_w
                available = max(geometry.content_h - 2 * geometry.card_padding - 0.65, 0.2)
            else:
                heading_w = col_w
                body_w = col_w
                available = geometry.content_h - 0.65
            check_text(f"分栏标题「{heading}」", heading, heading_w, subtitle_size, 0.55, line_factor=1.15)
            items = parse_bullets(body)
            all_items.extend(items)
            estimated = estimate_bullets_height(items, body_w, column_size)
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
        check_short_bullets(all_items)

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


def _check_rhythm(workspace: Workspace, slides: list[Slide], issues: list[Issue]) -> None:
    config = workspace.config

    if config.max_low_density_ratio is not None:
        counted = [slide for slide in slides if slide.type not in LOW_DENSITY_EXCLUDED_TYPES]
        low_density = [slide for slide in counted if slide.type in LOW_DENSITY_TYPES]
        limit = math.ceil(len(counted) * config.max_low_density_ratio - 1e-12)
        if len(low_density) > limit:
            issues.append(
                Issue(
                    "error",
                    "low-density-ratio",
                    f"低密度页面 {len(low_density)} 页，超过上限 {limit} 页（总页数 {len(counted)}，阈值 {config.max_low_density_ratio:g}）",
                )
            )

    if config.max_consecutive_text_pages is not None:
        limit = config.max_consecutive_text_pages
        run: list[Slide] = []

        def report_run() -> None:
            if len(run) > limit:
                issues.append(
                    Issue(
                        "warning",
                        "consecutive-text-pages",
                        f"连续 {len(run)} 页纯文字内容页，超过上限 {limit} 页",
                        run[0].rel_path,
                    )
                )
            run.clear()

        for slide in slides:
            if slide.type in TEXT_PAGE_TYPES:
                run.append(slide)
            else:
                report_run()
        report_run()

    if config.min_visual_page_ratio is not None:
        content = [slide for slide in slides if slide.type in CONTENT_TYPES]
        if len(content) >= 4:
            visual = [slide for slide in content if slide.type in HARD_VISUAL_TYPES]
            ratio = len(visual) / len(content)
            if ratio < config.min_visual_page_ratio:
                issues.append(
                    Issue(
                        "warning",
                        "visual-page-ratio",
                        f"内容页 {len(content)} 页中硬视觉载体 {len(visual)} 页，占比 {ratio:.2f} 低于阈值 {config.min_visual_page_ratio:.2f}",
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

    credits = _check_credits(workspace, issues)
    for slide in slides:
        _check_slide(slide, workspace, geometry, issues, credits)
    _check_rhythm(workspace, slides, issues)
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(issue.severity == "error" for issue in issues)


def check_root(root: str | Path = ".") -> tuple[list[Issue], Workspace]:
    workspace = load_workspace(root)
    return check_workspace(workspace), workspace
