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
IMAGE_TEXT_IMAGE_H = 4.8
CARD_HEADING_GAP = 0.18
CARD_ACCENT_H = 3 / 96
PROCESS_DOT_D = 0.34
PROCESS_CONNECTOR_PT = 2 / 96
PROCESS_NODE_PAD = 0.12
PROCESS_DOT_GAP = 0.22
PROCESS_HEADING_GAP = 0.12
METRICS_ACCENT_W = 4 / 96
METRICS_VALUE_H = 1.0
METRICS_LABEL_H = 0.74
METRICS_NOTE_H = 1.2
METRICS_BLOCK_GAP = 0.12


def visual_footer_text(caption: str, source: str) -> str:
    parts: list[str] = []
    if caption.strip():
        parts.append(caption.strip())
    if source.strip():
        parts.append(f"来源：{source.strip()}")
    return " · ".join(parts)


def visual_footer_height(footer: str) -> float:
    return VISUAL_FOOTER_H + VISUAL_FOOTER_GAP if footer.strip() else 0.0


@dataclass(frozen=True)
class TableLayout:
    col_width: float
    row_heights: list[float]

    @property
    def total_height(self) -> float:
        return sum(self.row_heights)


def estimate_table_layout(
    rows: list[list[str]],
    width_in: float,
    font_pt: float,
    available_h: float,
    *,
    line_factor: float = 1.15,
) -> TableLayout:
    """按等宽列与单元格内边距估算表格每行高度，检查器与渲染器共用。"""
    ncols = max(len(rows[0]), 1)
    col_width = width_in / ncols
    base = min(0.9, available_h / max(len(rows), 1))
    cell_width = max(col_width - 0.16, 0.2)
    heights: list[float] = []
    for row in rows:
        needed = max(
            estimate_paragraph_height(cell, cell_width, font_pt, line_factor=line_factor) + 0.08
            for cell in row
        )
        heights.append(max(base, needed))
    return TableLayout(col_width=col_width, row_heights=heights)


@dataclass(frozen=True)
class Geometry:
    slide_w: float
    slide_h: float
    margin_x: float = 0.7
    gap: float = 0.5
    card_gap: float = 0.35
    card_padding: float = 0.3
    card_radius: float = 0.12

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
    def content_top(self) -> float:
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


def card_grid_layout(geometry: Geometry, columns: int) -> CardGridLayout:
    gap = geometry.card_gap
    card_w = max((geometry.content_w - gap * (columns - 1)) / columns, 0.1)
    padding = geometry.card_padding
    return CardGridLayout(
        columns=columns,
        card_w=card_w,
        card_h=geometry.content_h,
        card_gap=gap,
        padding=padding,
        radius=geometry.card_radius,
        inner_w=max(card_w - 2 * padding, 0.1),
        inner_h=max(geometry.content_h - 2 * padding, 0.1),
    )


def process_layout(geometry: Geometry, count: int, direction: str) -> ProcessLayout:
    n = max(count, 1)
    if direction == "vertical":
        text_w = max(geometry.content_w - PROCESS_DOT_D - 0.35, 0.5)
        return ProcessLayout(direction, n, geometry.content_w, text_w, geometry.content_h / n)
    node_w = geometry.content_w / n
    text_w = max(node_w - 2 * PROCESS_NODE_PAD, 0.5)
    return ProcessLayout(direction, n, node_w, text_w, geometry.content_h)


def metrics_layout(geometry: Geometry, columns: int, footer_h: float = 0.0) -> MetricsLayout:
    n = max(columns, 1)
    col_w = max((geometry.content_w - geometry.card_gap * (n - 1)) / n, 0.1)
    inner_w = max(col_w - METRICS_ACCENT_W - 2 * geometry.card_padding, 0.1)
    block_top = geometry.content_top
    block_h = max(geometry.content_h - footer_h, 0.5)
    content_h = METRICS_VALUE_H + METRICS_BLOCK_GAP + METRICS_LABEL_H + METRICS_BLOCK_GAP + METRICS_NOTE_H
    top = block_top + max((block_h - content_h) / 2, 0.2)
    value_top = top
    label_top = value_top + METRICS_VALUE_H + METRICS_BLOCK_GAP
    note_top = label_top + METRICS_LABEL_H + METRICS_BLOCK_GAP
    return MetricsLayout(
        n,
        col_w,
        geometry.card_gap,
        METRICS_ACCENT_W,
        geometry.card_padding,
        inner_w,
        block_top,
        block_h,
        value_top,
        METRICS_VALUE_H,
        label_top,
        METRICS_LABEL_H,
        note_top,
        METRICS_NOTE_H,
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
    if capacity <= 0:
        return 1
    units = char_units(text) + prefix_units
    if units <= 0:
        return 1
    return max(1, math.ceil(units / capacity))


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
