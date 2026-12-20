"""布局常量与文本溢出估算。

检查器与渲染器共用这些几何参数，保证「估算会溢出」与「实际渲染区域」一致。
"""

from __future__ import annotations

import math
import unicodedata
from dataclasses import dataclass


VISUAL_FOOTER_H = 0.42
VISUAL_FOOTER_GAP = 0.16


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

    @property
    def margin_x(self) -> float:
        return 0.7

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
        return 0.5

    @property
    def column_w(self) -> float:
        return (self.content_w - self.column_gap) / 2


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
