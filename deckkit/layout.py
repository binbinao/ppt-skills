"""布局常量与文本溢出估算。

检查器与渲染器共用这些几何参数，保证「估算会溢出」与「实际渲染区域」一致。
"""

from __future__ import annotations

import math
import unicodedata
from dataclasses import dataclass
from typing import Any


VISUAL_FOOTER_H = 0.42
VISUAL_FOOTER_GAP = 0.16
FULL_BLEED_SIDE_WIDTH = 0.55
FULL_BLEED_CENTER_WIDTH = 0.65
FULL_BLEED_TOP = 0.7
IMAGE_TEXT_IMAGE_H = 4.8
CARD_HEADING_GAP = 0.18
CARD_ACCENT_H = 3 / 96
CARD_ROW_GAP = 0.12
CARD_ROW_PADDING_V = 0.12
CARD_ROW_COLUMN_GAP = 0.25
CARD_ROW_HEADING_RATIO = 0.2
CARD_ROW_HEADING_MIN = 1.6
CARD_ROW_HEADING_MAX = 3.0
PROCESS_DOT_D = 0.34
PROCESS_CONNECTOR_PT = 2 / 96
PROCESS_NODE_PAD = 0.12
PROCESS_DOT_GAP = 0.22
PROCESS_HEADING_GAP = 0.12
METRICS_ACCENT_W = 4 / 96
METRICS_GAP = 0.24
METRICS_PADDING = 0.24
METRICS_VALUE_H = 1.0
METRICS_LABEL_H = 0.74
METRICS_NOTE_H = 1.2
METRICS_BLOCK_GAP = 0.12
IMAGE_HEADER_TITLE_H = 0.72
IMAGE_HEADER_CLAIM_TOP = 1.33
IMAGE_HEADER_CLAIM_H = 0.5
GRID_CAPTION_H = 0.3
GRID_CAPTION_GAP = 0.1
FULL_FOOTER_BOTTOM = 1.15
FULL_CLAIM_H = 1.8
FULL_TITLE_H = 1.25
FULL_TITLE_GAP = 0.15
ANNOTATE_RATIO = 59
ANNOTATE_BADGE_D = 0.34
ANNOTATE_TEXT_GAP = 0.48
ANNOTATE_ITEM_GAP = 0.2
TABLE_MIN_COL_RATIO = 0.18
TABLE_MAX_COL_RATIO = 0.55
TABLE_CELL_PAD_X = 0.16
TABLE_CELL_PAD_Y = 0.08
TABLE_CELL_WRAP_SAFETY = 0.1
ANNOTATE_FIRST_LINE_CENTER_RATIO = 1.03


def visual_footer_text(caption: str, source: str) -> str:
    parts: list[str] = []
    if caption.strip():
        parts.append(caption.strip())
    if source.strip():
        parts.append(f"来源：{source.strip()}")
    return " · ".join(parts)


def visual_footer_height(
    footer: str,
    *,
    width: float | None = None,
    font_pt: float = 12.0,
    line_factor: float = 1.15,
) -> float:
    if not footer.strip():
        return 0.0
    if width is None:
        return VISUAL_FOOTER_H + VISUAL_FOOTER_GAP
    return estimate_paragraph_height(
        footer, width, font_pt, line_factor=line_factor
    ) + VISUAL_FOOTER_GAP


def visual_footer_text_height(
    footer: str,
    width: float,
    font_pt: float = 12.0,
    line_factor: float = 1.15,
) -> float:
    if not footer.strip():
        return 0.0
    return estimate_paragraph_height(footer, width, font_pt, line_factor=line_factor)


@dataclass(frozen=True)
class TableLayout:
    col_widths: tuple[float, ...]
    row_heights: list[float]

    @property
    def total_height(self) -> float:
        return sum(self.row_heights)


def _clamped_column_ratios(weights: list[float]) -> list[float]:
    n = len(weights)
    if n == 0:
        return []
    if n == 1:
        return [1.0]
    lower = min(TABLE_MIN_COL_RATIO, 1.0 / n)
    upper = max(TABLE_MAX_COL_RATIO, 1.0 / n)
    fixed: dict[int, float] = {}
    while len(fixed) < n:
        remaining = 1.0 - sum(fixed.values())
        free = [i for i in range(n) if i not in fixed]
        weight_sum = sum(max(weights[i], 0.0) for i in free)
        if weight_sum <= 0:
            candidate = {i: remaining / len(free) for i in free}
        else:
            candidate = {
                i: remaining * max(weights[i], 0.0) / weight_sum for i in free
            }
        for i, ratio in candidate.items():
            if ratio < lower:
                fixed[i] = lower
                break
            if ratio > upper:
                fixed[i] = upper
                break
        else:
            fixed.update(candidate)
    return [fixed[i] for i in range(n)]


def estimate_table_layout(
    rows: list[list[str]],
    width_in: float,
    font_pt: float,
    available_h: float,
    *,
    line_factor: float = 1.15,
    content_aware: bool = False,
) -> TableLayout:
    """估算表格列宽与每行高度；v1 按内容量分配列宽，检查器与渲染器共用。"""
    ncols = max(len(rows[0]), 1)
    if content_aware:
        weights = [
            math.sqrt(
                max(
                    (
                        char_units(row[c])
                        for row in rows
                        if c < len(row)
                    ),
                    default=1.0,
                )
            )
            or 1.0
            for c in range(ncols)
        ]
        ratios = _clamped_column_ratios(weights)
        col_widths = tuple(width_in * ratio for ratio in ratios)
    else:
        col_widths = tuple(width_in / ncols for _ in range(ncols))
    nrows = max(len(rows), 1)
    base = min(0.9, available_h / max(nrows, 1))
    vertical_pad = TABLE_CELL_PAD_Y * 2 if content_aware else 0.08
    horizontal_pad = TABLE_CELL_PAD_X + (TABLE_CELL_WRAP_SAFETY if content_aware else 0.0)
    needed_heights = [
        max(
            estimate_paragraph_height(
                cell,
                max(col_widths[c] - horizontal_pad, 0.2),
                font_pt,
                line_factor=line_factor,
            )
            + vertical_pad
            for c, cell in enumerate(row)
        )
        for row in rows
    ]
    if content_aware:
        needed_total = sum(needed_heights)
        target_total = max(base * nrows, needed_total)
        if 0 < needed_total < target_total:
            extra = target_total - needed_total
            heights = [needed + extra * needed / needed_total for needed in needed_heights]
        else:
            heights = needed_heights
    else:
        heights = [max(base, needed) for needed in needed_heights]
    return TableLayout(col_widths=col_widths, row_heights=heights)


@dataclass(frozen=True)
class ImagePlacement:
    left: float
    top: float
    width: float
    height: float
    crop_left: float = 0.0
    crop_top: float = 0.0
    crop_right: float = 0.0
    crop_bottom: float = 0.0


def image_placement(
    container_left: float,
    container_top: float,
    container_w: float,
    container_h: float,
    pixel_w: int | float,
    pixel_h: int | float,
    *,
    fit: str = "contain",
    focus: str = "center",
) -> ImagePlacement:
    """计算图片在容器内的绘制矩形与 cover 裁剪比例，渲染器与检查器共用。"""
    if pixel_w <= 0 or pixel_h <= 0:
        raise ValueError("图片像素尺寸必须为正数")
    if fit not in {"contain", "cover"}:
        raise ValueError("fit 只能是 contain 或 cover")
    if focus not in {"center", "top", "bottom", "left", "right"}:
        raise ValueError("focus 只能是 center、top、bottom、left 或 right")
    cw = max(container_w, 0.01)
    ch = max(container_h, 0.01)
    if fit == "contain":
        scale = min(cw / pixel_w, ch / pixel_h)
        width = pixel_w * scale
        height = pixel_h * scale
        left = container_left + (cw - width) / 2
        top = container_top + (ch - height) / 2
        return ImagePlacement(left, top, width, height)
    scale = max(cw / pixel_w, ch / pixel_h)
    drawn_w = pixel_w * scale
    drawn_h = pixel_h * scale
    excess_x = max((drawn_w - cw) / drawn_w, 0.0)
    excess_y = max((drawn_h - ch) / drawn_h, 0.0)
    if focus == "left":
        crop_left, crop_right = 0.0, excess_x
    elif focus == "right":
        crop_left, crop_right = excess_x, 0.0
    else:
        crop_left = crop_right = excess_x / 2
    if focus == "top":
        crop_top, crop_bottom = 0.0, excess_y
    elif focus == "bottom":
        crop_top, crop_bottom = excess_y, 0.0
    else:
        crop_top = crop_bottom = excess_y / 2
    return ImagePlacement(container_left, container_top, cw, ch, crop_left, crop_top, crop_right, crop_bottom)


@dataclass(frozen=True)
class Geometry:
    slide_w: float
    slide_h: float
    margin_x: float = 0.7
    gap: float = 0.5
    card_gap: float = 0.35
    card_padding: float = 0.3
    card_radius: float = 0.12
    claim_h: float = 0.0

    @property
    def content_w(self) -> float:
        return self.slide_w - 2 * self.margin_x

    @property
    def title_top(self) -> float:
        return 0.55

    @property
    def title_h(self) -> float:
        return 1.15

    @property
    def claim_top(self) -> float:
        return self.title_top + self.title_h + 0.02

    @property
    def content_top(self) -> float:
        if self.claim_h > 0:
            return self.claim_top + self.claim_h + 0.08
        return 1.95

    @property
    def footer_y(self) -> float:
        return self.slide_h - 0.5

    @property
    def content_bottom(self) -> float:
        return self.slide_h - 0.75

    @property
    def content_h(self) -> float:
        return self.content_bottom - self.content_top

    @property
    def column_gap(self) -> float:
        return self.gap

    @property
    def column_w(self) -> float:
        return (self.content_w - self.column_gap) / 2


@dataclass(frozen=True)
class SplitLayout:
    first_x: float
    first_w: float
    second_x: float
    second_w: float


@dataclass(frozen=True)
class ProcessLayout:
    direction: str
    count: int
    node_w: float
    text_w: float
    available_h: float


@dataclass(frozen=True)
class MetricsLayout:
    columns: int
    col_w: float
    col_gap: float
    bar_w: float
    padding: float
    inner_w: float
    block_top: float
    block_h: float
    value_top: float
    value_h: float
    label_top: float
    label_h: float
    note_top: float
    note_h: float

    def left(self, geometry: Geometry, index: int) -> float:
        return geometry.margin_x + index * (self.col_w + self.col_gap)


@dataclass(frozen=True)
class ImageGridLayout:
    columns: int
    rows: int
    cell_w: float
    row_h: float
    image_h: float
    caption_h: float
    gap: float

    def cell_left(self, geometry: Geometry, index: int) -> float:
        return geometry.margin_x + (index % self.columns) * (self.cell_w + self.gap)

    def cell_top(self, geometry: Geometry, index: int) -> float:
        return geometry.content_top + (index // self.columns) * (self.row_h + self.gap)


@dataclass(frozen=True)
class CardGridLayout:
    columns: int
    card_w: float
    card_h: float
    card_gap: float
    padding: float
    radius: float
    inner_w: float
    inner_h: float

    def left(self, geometry: Geometry, index: int) -> float:
        return geometry.margin_x + index * (self.card_w + self.card_gap)


@dataclass(frozen=True)
class CardRowLayout:
    rows: int
    card_w: float
    card_h: float
    card_gap: float
    padding_h: float
    padding_v: float
    heading_w: float
    column_gap: float
    inner_h: float
    body_w: float

    def top(self, geometry: Geometry, index: int) -> float:
        return geometry.content_top + index * (self.card_h + self.card_gap)


def card_row_layout(geometry: Geometry, rows: int, footer_h: float = 0.0) -> CardRowLayout:
    n = max(rows, 1)
    gap = min(geometry.card_gap, CARD_ROW_GAP)
    padding_h = geometry.card_padding
    padding_v = min(geometry.card_padding, CARD_ROW_PADDING_V)
    available_h = max(geometry.content_h - footer_h, 0.5)
    card_w = geometry.content_w
    card_h = max((available_h - gap * (n - 1)) / n, 0.35)
    inner_w = max(card_w - 2 * padding_h, 0.1)
    heading_w = min(
        max(inner_w * CARD_ROW_HEADING_RATIO, CARD_ROW_HEADING_MIN),
        CARD_ROW_HEADING_MAX,
        max(inner_w - CARD_ROW_COLUMN_GAP - 1.0, 0.5),
    )
    body_w = max(inner_w - heading_w - CARD_ROW_COLUMN_GAP, 0.5)
    return CardRowLayout(
        rows=n,
        card_w=card_w,
        card_h=card_h,
        card_gap=gap,
        padding_h=padding_h,
        padding_v=padding_v,
        heading_w=heading_w,
        column_gap=CARD_ROW_COLUMN_GAP,
        inner_h=max(card_h - 2 * padding_v, 0.1),
        body_w=body_w,
    )


def _theme_number(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    return number if math.isfinite(number) else default


def geometry_from_theme(theme: dict[str, Any]) -> Geometry:
    size = theme.get("slide_size")
    size = size if isinstance(size, dict) else {}
    layout = theme.get("layout")
    layout = layout if isinstance(layout, dict) else {}
    return Geometry(
        slide_w=_theme_number(size.get("width"), 13.333),
        slide_h=_theme_number(size.get("height"), 7.5),
        margin_x=_theme_number(layout.get("margin_x"), 0.7),
        gap=_theme_number(layout.get("gap"), 0.5),
        card_gap=_theme_number(layout.get("card_gap"), 0.35),
        card_padding=_theme_number(layout.get("card_padding"), 0.3),
        card_radius=_theme_number(layout.get("card_radius"), 0.12),
    )


def split_layout(geometry: Geometry, first_ratio: float, *, gap: float | None = None) -> SplitLayout:
    """按第一栏占比（0 到 100）把内容区分成两栏，栏间距取 layout.gap。"""
    gap_in = geometry.gap if gap is None else gap
    usable = max(geometry.content_w - gap_in, 0.0)
    first_w = usable * first_ratio / 100.0
    second_w = usable - first_w
    return SplitLayout(
        first_x=geometry.margin_x,
        first_w=first_w,
        second_x=geometry.margin_x + first_w + gap_in,
        second_w=second_w,
    )


def image_grid_layout(
    geometry: Geometry,
    count: int,
    columns: int,
    footer_h: float,
    has_captions: bool,
) -> ImageGridLayout:
    gap = geometry.card_gap
    rows = max(math.ceil(max(count, 1) / max(columns, 1)), 1)
    cell_w = max((geometry.content_w - gap * (columns - 1)) / columns, 0.3)
    available = max(geometry.content_h - footer_h, 0.5)
    row_h = max((available - gap * (rows - 1)) / rows, 0.4)
    caption_h = GRID_CAPTION_H + GRID_CAPTION_GAP if has_captions else 0.0
    image_h = max(row_h - caption_h, 0.2)
    return ImageGridLayout(columns, rows, cell_w, row_h, image_h, caption_h, gap)


def single_image_layout(
    geometry: Geometry,
    pixel_w: int | float,
    pixel_h: int | float,
    *,
    has_header: bool,
    footer_h: float,
    fit: str = "contain",
    focus: str = "center",
) -> tuple[ImagePlacement, float]:
    avail_top = geometry.content_top if has_header else 0.7
    avail_h = max((geometry.footer_y - 0.2) - avail_top, 0.5)
    container_h = max(avail_h - footer_h, 0.5)
    rect = image_placement(
        geometry.margin_x,
        avail_top,
        geometry.content_w,
        container_h,
        pixel_w,
        pixel_h,
        fit=fit,
        focus=focus,
    )
    return rect, rect.top + rect.height + VISUAL_FOOTER_GAP


def image_text_placement(
    geometry: Geometry,
    image_x: float,
    image_w: float,
    pixel_w: int | float,
    pixel_h: int | float,
    *,
    caption_h: float,
    caption_gap: float,
    fit: str = "contain",
    focus: str = "center",
) -> tuple[ImagePlacement, float]:
    container_h = max(min(IMAGE_TEXT_IMAGE_H, geometry.content_h) - caption_h - caption_gap, 0.5)
    rect = image_placement(
        image_x,
        geometry.content_top,
        image_w,
        container_h,
        pixel_w,
        pixel_h,
        fit=fit,
        focus=focus,
    )
    return rect, rect.top + rect.height + caption_gap


def full_bleed_footer_top(geometry: Geometry) -> float:
    return geometry.slide_h - FULL_FOOTER_BOTTOM


def full_bleed_claim_top(geometry: Geometry) -> float:
    return full_bleed_footer_top(geometry) - 0.25 - FULL_CLAIM_H


def full_bleed_title_top(geometry: Geometry) -> float:
    return max(0.7, full_bleed_claim_top(geometry) - FULL_TITLE_GAP - FULL_TITLE_H)


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h


@dataclass(frozen=True)
class FullBleedLayout:
    safe: Rect
    title: Rect | None
    claim: Rect
    footer: Rect | None
    footer_text: str

    @property
    def bottom(self) -> float:
        points = [self.claim.bottom]
        if self.title is not None:
            points.append(self.title.bottom)
        if self.footer is not None:
            points.append(self.footer.bottom)
        return max(points)


def full_bleed_layout(
    geometry: Geometry,
    *,
    focal_side: str,
    title: str,
    claim: str,
    caption: str,
    source: str,
    title_pt: float,
    claim_pt: float,
    small_pt: float,
    claim_h: float,
    title_max_lines: int = 2,
    claim_max_lines: int = 2,
) -> FullBleedLayout:
    """按构图角色计算 image_full 的文字安全区与真实文字块矩形。"""
    content_w = geometry.content_w
    width_ratio = FULL_BLEED_CENTER_WIDTH if focal_side == "center" else FULL_BLEED_SIDE_WIDTH
    safe_w = content_w * width_ratio
    if focal_side == "left":
        safe_x = geometry.margin_x
    elif focal_side == "right":
        safe_x = geometry.margin_x + content_w - safe_w
    else:
        safe_x = geometry.margin_x + (content_w - safe_w) / 2
    safe_bottom = full_bleed_footer_top(geometry)
    safe = Rect(safe_x, FULL_BLEED_TOP, safe_w, max(safe_bottom - FULL_BLEED_TOP, 0.0))
    footer_text = visual_footer_text(caption, source)
    title_h = (
        title_max_lines * title_pt * 1.05 / 72.0 if title.strip() else 0.0
    )
    claim_block_h = claim_h if claim.strip() else 0.0
    footer_h = visual_footer_text_height(footer_text, safe_w, small_pt, 1.15) if footer_text else 0.0
    gap = geometry.gap
    stack_h = title_h + claim_block_h + footer_h
    if title_h and (claim_block_h or footer_h):
        stack_h += gap
    if footer_h and (title_h or claim_block_h):
        stack_h += gap
    usable_h = max(safe.h, 0.0)
    top = safe.y + max((usable_h - stack_h) / 2.0, 0.0)
    y = top
    title_rect: Rect | None = None
    if title_h:
        title_rect = Rect(safe_x, y, safe_w, title_h)
        y += title_h + (gap if (claim_block_h or footer_h) else 0.0)
    claim_rect = Rect(safe_x, y, safe_w, claim_block_h)
    if claim_block_h:
        y += claim_block_h + (gap if footer_h else 0.0)
    footer_rect = Rect(safe_x, y, safe_w, footer_h) if footer_h else None
    return FullBleedLayout(safe, title_rect, claim_rect, footer_rect, footer_text)


@dataclass(frozen=True)
class AnnotateLayout:
    split: SplitLayout
    available_h: float
    badge_d: float
    text_gap: float
    item_gap: float

    @property
    def text_width(self) -> float:
        return max(self.split.second_w - self.text_gap, 0.3)


def annotate_layout(geometry: Geometry, footer_h: float) -> AnnotateLayout:
    return AnnotateLayout(
        split=split_layout(geometry, ANNOTATE_RATIO),
        available_h=max(geometry.content_h - footer_h, 0.5),
        badge_d=ANNOTATE_BADGE_D,
        text_gap=ANNOTATE_TEXT_GAP,
        item_gap=ANNOTATE_ITEM_GAP,
    )


def annotate_item_height(text: str, text_width: float, font_pt: float) -> float:
    return max(estimate_paragraph_height(text, text_width, font_pt), ANNOTATE_BADGE_D)


def annotate_marker_top(row_top: float, font_pt: float, badge_d: float) -> float:
    """把右侧编号上缘定位到说明首行文字中心。"""
    first_line_center = font_pt * ANNOTATE_FIRST_LINE_CENTER_RATIO / 72.0
    return row_top + first_line_center - badge_d / 2.0


def annotate_legend_height(texts: list[str], text_width: float, font_pt: float, item_gap: float) -> float:
    if not texts:
        return 0.0
    heights = [annotate_item_height(text, text_width, font_pt) for text in texts]
    return sum(heights) + item_gap * (len(texts) - 1)


def annotate_legend_tops(
    y_positions: list[float],
    texts: list[str],
    text_width: float,
    font_pt: float,
    *,
    placement_top: float,
    placement_height: float,
    content_top: float,
    available_h: float,
    item_gap: float,
) -> list[float]:
    """把图例行中心对齐到图中 marker，并避免相邻行重叠。"""
    if not texts:
        return []
    heights = [annotate_item_height(text, text_width, font_pt) for text in texts]
    max_bottom = content_top + available_h
    tops: list[float] = []
    for y, height in zip(y_positions, heights):
        marker_y = placement_top + y * placement_height
        top = min(max(marker_y - height / 2, content_top), max_bottom - height)
        tops.append(max(top, content_top))
    for i in range(1, len(tops)):
        tops[i] = max(tops[i], tops[i - 1] + heights[i - 1] + item_gap)
    overflow = tops[-1] + heights[-1] - max_bottom
    if overflow > 0:
        tops[-1] -= overflow
        for i in range(len(tops) - 2, -1, -1):
            tops[i] = min(tops[i], tops[i + 1] - heights[i] - item_gap)
        if tops[0] < content_top:
            shift = content_top - tops[0]
            tops = [top + shift for top in tops]
    return tops


def card_grid_layout(geometry: Geometry, columns: int, footer_h: float = 0.0) -> CardGridLayout:
    gap = geometry.card_gap
    card_w = max((geometry.content_w - gap * (columns - 1)) / columns, 0.1)
    padding = geometry.card_padding
    card_h = max(geometry.content_h - footer_h, 0.5)
    return CardGridLayout(
        columns=columns,
        card_w=card_w,
        card_h=card_h,
        card_gap=gap,
        padding=padding,
        radius=geometry.card_radius,
        inner_w=max(card_w - 2 * padding, 0.1),
        inner_h=max(card_h - 2 * padding, 0.1),
    )


def process_layout(
    geometry: Geometry, count: int, direction: str, footer_h: float = 0.0
) -> ProcessLayout:
    n = max(count, 1)
    content_h = max(geometry.content_h - footer_h, 0.5)
    if direction == "vertical":
        text_w = max(geometry.content_w - PROCESS_DOT_D - 0.35, 0.5)
        return ProcessLayout(direction, n, geometry.content_w, text_w, content_h / n)
    node_w = geometry.content_w / n
    text_w = max(node_w - 2 * PROCESS_NODE_PAD, 0.5)
    return ProcessLayout(direction, n, node_w, text_w, content_h)


def metric_note_size(sizes: dict[str, Any], v1: bool) -> float:
    small = _theme_number(sizes.get("small"), 12.0)
    if not v1:
        return small
    return _theme_number(sizes.get("column"), small)


def metrics_layout(
    geometry: Geometry,
    columns: int,
    footer_h: float = 0.0,
    *,
    follow_label: bool = False,
) -> MetricsLayout:
    n = max(columns, 1)
    gap = min(geometry.card_gap, METRICS_GAP) if follow_label else geometry.card_gap
    padding = (
        min(geometry.card_padding, METRICS_PADDING) if follow_label else geometry.card_padding
    )
    col_w = max((geometry.content_w - gap * (n - 1)) / n, 0.1)
    inner_w = max(col_w - METRICS_ACCENT_W - 2 * padding, 0.1)
    block_top = geometry.content_top
    block_h = max(geometry.content_h - footer_h, 0.5)
    content_h = METRICS_VALUE_H + METRICS_BLOCK_GAP + METRICS_LABEL_H + METRICS_BLOCK_GAP + METRICS_NOTE_H
    if block_h >= content_h + 2 * padding:
        value_top = block_top + padding
        label_top = value_top + METRICS_VALUE_H + METRICS_BLOCK_GAP
    else:
        value_top = block_top + max((block_h - content_h) / 2, 0.2)
        label_top = value_top + METRICS_VALUE_H + METRICS_BLOCK_GAP
    if follow_label:
        note_top = label_top + METRICS_LABEL_H + METRICS_BLOCK_GAP
        note_h = max(block_top + block_h - padding - note_top, 0.2)
    else:
        label_bottom = label_top + METRICS_LABEL_H
        if block_h >= content_h + 2 * padding:
            note_top = max(
                block_top + block_h - padding - METRICS_NOTE_H,
                label_bottom + METRICS_BLOCK_GAP,
            )
        else:
            note_top = label_bottom + METRICS_BLOCK_GAP
        note_h = METRICS_NOTE_H
    return MetricsLayout(
        n,
        col_w,
        gap,
        METRICS_ACCENT_W,
        padding,
        inner_w,
        block_top,
        block_h,
        value_top,
        METRICS_VALUE_H,
        label_top,
        METRICS_LABEL_H,
        note_top,
        note_h,
    )


def char_units(text: str) -> float:
    """把字符串折算成「全角字符宽度」单位。"""
    units = 0.0
    for ch in text:
        if ch == "\t":
            units += 2.0
        elif ch == " ":
            units += 0.3
        elif unicodedata.east_asian_width(ch) in ("W", "F"):
            units += 1.0
        else:
            units += 0.55
    return units


def estimate_lines(text: str, width_in: float, font_pt: float, prefix_units: float = 0.0) -> int:
    em = font_pt / 72.0
    capacity = width_in / em
    explicit_lines = text.split("\n")
    if capacity <= 0:
        return max(1, len(explicit_lines))
    total = 0
    for index, line in enumerate(explicit_lines):
        units = char_units(line) + (prefix_units if index == 0 else 0.0)
        total += max(1, math.ceil(units / capacity)) if units > 0 else 1
    return total


def estimate_paragraph_height(
    text: str,
    width_in: float,
    font_pt: float,
    *,
    prefix_units: float = 0.0,
    line_factor: float = 1.35,
    spacing_pt: float = 0.0,
) -> float:
    lines = estimate_lines(text, width_in, font_pt, prefix_units=prefix_units)
    return lines * font_pt * line_factor / 72.0 + spacing_pt / 72.0


def fit_metric_value_font(value: str, width: float, base_size: float, min_size: float) -> tuple[float, bool]:
    units = max(char_units(value), 0.1)
    fitting = width * 72.0 / units
    if fitting < min_size:
        return min_size, True
    return min(base_size, fitting), False


def estimate_bullets_height(
    items: list[tuple[int, str]],
    width_in: float,
    font_pt: float,
    *,
    spacing_pt: float = 8.0,
    line_factor: float = 1.35,
) -> float:
    total = 0.0
    for level, text in items:
        indent = 0.35 * min(level, 1)
        cap_width = max(width_in - indent - 0.3, 0.5)
        total += estimate_paragraph_height(
            text,
            cap_width,
            font_pt,
            prefix_units=2.0,
            line_factor=line_factor,
            spacing_pt=spacing_pt,
        )
    return total
