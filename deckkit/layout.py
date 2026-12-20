"""布局常量与文本溢出估算。

检查器与渲染器共用这些几何参数，保证「估算会溢出」与「实际渲染区域」一致。
"""

from __future__ import annotations

import math
import unicodedata
from dataclasses import dataclass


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
