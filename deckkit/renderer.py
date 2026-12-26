"""把 slides/*.md 渲染为可编辑的 .pptx。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from .layout import (
    CARD_ACCENT_H,
    CARD_HEADING_GAP,
    FULL_CLAIM_H,
    FULL_TITLE_H,
    GRID_CAPTION_GAP,
    GRID_CAPTION_H,
    IMAGE_HEADER_CLAIM_H,
    IMAGE_HEADER_CLAIM_TOP,
    IMAGE_HEADER_TITLE_H,
    IMAGE_TEXT_IMAGE_H,
    METRICS_ACCENT_W,
    PROCESS_CONNECTOR_PT,
    PROCESS_DOT_D,
    PROCESS_DOT_GAP,
    PROCESS_HEADING_GAP,
    VISUAL_FOOTER_GAP,
    VISUAL_FOOTER_H,
    Geometry,
    ImagePlacement,
    TableLayout,
    annotate_item_height,
    annotate_layout,
    annotate_legend_tops,
    annotate_marker_top,
    card_grid_layout,
    card_row_layout,
    estimate_paragraph_height,
    estimate_table_layout,
    fit_metric_value_font,
    full_bleed_claim_top,
    full_bleed_footer_top,
    full_bleed_layout,
    full_bleed_title_top,
    geometry_from_theme,
    image_grid_layout,
    image_placement,
    image_text_placement,
    metric_note_size,
    metrics_layout,
    process_layout,
    single_image_layout,
    split_layout,
    visual_footer_height,
    visual_footer_text,
    visual_footer_text_height,
)
from .model import (
    ChartData,
    Slide,
    Workspace,
    card_columns,
    image_align,
    image_annotations,
    image_fit_focus,
    image_grid_columns,
    image_grid_items,
    image_scrim,
    image_text_settings,
    is_bullet_body,
    load_slides,
    parse_bullets,
    parse_chart_data_spec,
    parse_inline,
    parse_metrics_items,
    parse_process_steps,
    parse_sections,
    parse_table_with_alignment,
    process_direction,
    table_font_size,
    two_column_settings,
)
from .visual import (
    asset_key,
    claim_slot_height,
    density_factor,
    get_composition_role,
    get_image_role,
    grid_columns_for_density,
    grid_item_caption,
    grid_sources_mode,
    image_text_ratio,
    is_visual_v1,
    load_asset_manifest,
    manifest_focus,
    slide_geometry,
    two_column_ratio,
)


@dataclass
class BuildResult:
    path: Path
    slide_count: int


def _rgb(value: str) -> RGBColor:
    raw = value.strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    return RGBColor(int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


def _set_font(run, name: str, size: float, color: RGBColor, *, bold: bool = False, italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    latin = rpr.find(qn("a:latin"))
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rpr, qn("a:ea"))
    ea.set("typeface", name)
    if latin is not None:
        latin.addnext(ea)


def _add_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    *,
    font_name: str,
    size: float,
    color: RGBColor,
    bold: bool = False,
    italic: bool = False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
    space_after: float = 0,
    inline: bool = False,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    lines = text.split("\n") if text else [""]
    for i, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = line_spacing
        if space_after:
            paragraph.space_after = Pt(space_after)
        if inline:
            for seg_text, seg_bold in parse_inline(line):
                run = paragraph.add_run()
                run.text = seg_text
                _set_font(run, font_name, size, color, bold=bold or seg_bold, italic=italic)
        else:
            run = paragraph.add_run()
            run.text = line
            _set_font(run, font_name, size, color, bold=bold, italic=italic)
    return box


def _add_rect(slide, left: float, top: float, width: float, height: float, color: RGBColor):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    return shape


def _add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[int, str]],
    *,
    font_name: str,
    size: float,
    color: RGBColor,
    min_font_pt: float = 12.0,
    anchor=MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    for i, (level, text) in enumerate(items):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.line_spacing = 1.15
        paragraph.space_after = Pt(8 if level == 0 else 4)
        ppr = paragraph._p.get_or_add_pPr()
        ppr.set("marL", str(int(Inches(0.35 * min(level, 1)))))
        ppr.set("indent", str(int(-Inches(0.25))))
        bullet_size = max(size - 2 * min(level, 1), min_font_pt)
        prefix = "• " if level == 0 else "– "
        prefix_run = paragraph.add_run()
        prefix_run.text = prefix
        _set_font(prefix_run, font_name, bullet_size, color, bold=False)
        for seg_text, seg_bold in parse_inline(text):
            run = paragraph.add_run()
            run.text = seg_text
            _set_font(run, font_name, bullet_size, color, bold=seg_bold)
    return box


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    geometry: Geometry,
    workspace: Workspace,
    *,
    row: bool = False,
):
    colors = workspace.theme["colors"]
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(colors["surface"])
    shape.line.color.rgb = _rgb(colors["border"])
    shape.line.width = Pt(1)
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    try:
        shape.adjustments[0] = min(0.5, geometry.card_radius / max(min(width, height), 0.01))
    except Exception:
        pass
    if row:
        inset = min(geometry.card_radius, max(height / 4, 0.0))
        _add_rect(
            slide,
            left,
            top + inset,
            METRICS_ACCENT_W,
            max(height - 2 * inset, 0.05),
            _rgb(colors["accent"]),
        )
    else:
        line_w = max(width - 2 * geometry.card_radius, 0.0)
        if line_w > 0:
            _add_rect(slide, left + geometry.card_radius, top, line_w, CARD_ACCENT_H, _rgb(colors["accent"]))
    return shape


def _add_dot(slide, left: float, top: float, diameter: float, label: str, workspace: Workspace):
    colors = workspace.theme["colors"]
    fonts = workspace.theme["fonts"]
    sizes = workspace.theme["sizes"]
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        Inches(left),
        Inches(top),
        Inches(diameter),
        Inches(diameter),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(colors["accent"])
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    paragraph.line_spacing = 1.0
    run = paragraph.add_run()
    run.text = label
    _set_font(run, fonts["heading"], float(sizes["small"]), _rgb(colors["on_accent"]), bold=True)
    return shape


def _add_metric_panel(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    bar_w: float,
    geometry: Geometry,
    workspace: Workspace,
):
    colors = workspace.theme["colors"]
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(colors["surface"])
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    try:
        shape.adjustments[0] = min(0.5, geometry.card_radius / max(min(width, height), 0.01))
    except Exception:
        pass
    inset = min(geometry.card_radius, max(height / 4, 0.0))
    _add_rect(slide, left, top + inset, bar_w, max(height - 2 * inset, 0.05), _rgb(colors["accent"]))
    return shape


def _add_connector(
    slide,
    left: float,
    top: float,
    length: float,
    *,
    vertical: bool = False,
    color: RGBColor,
    thickness: float = 0.02,
):
    if vertical:
        return _add_rect(slide, left - thickness / 2, top, thickness, length, color)
    return _add_rect(slide, left, top - thickness / 2, length, thickness, color)


def _add_metric_block(
    slide,
    left: float,
    width: float,
    *,
    value: str,
    value_top: float,
    value_h: float,
    value_size: float,
    label: str,
    label_top: float,
    label_h: float,
    label_size: float,
    note: str,
    note_top: float,
    note_h: float,
    note_size: float,
    value_color: RGBColor,
    label_color: RGBColor,
    note_color: RGBColor,
    fonts: dict[str, Any],
    note_anchor: MSO_ANCHOR = MSO_ANCHOR.BOTTOM,
) -> None:
    _add_text(
        slide,
        left,
        value_top,
        width,
        value_h,
        value,
        font_name=fonts["heading"],
        size=value_size,
        color=value_color,
        bold=True,
        anchor=MSO_ANCHOR.BOTTOM,
    )
    _add_text(
        slide,
        left,
        label_top,
        width,
        label_h,
        label,
        font_name=fonts["heading"],
        size=label_size,
        color=label_color,
        bold=True,
    )
    if note:
        _add_text(
            slide,
            left,
            note_top,
            width,
            note_h,
            note,
            font_name=fonts["body"],
            size=note_size,
            color=note_color,
            anchor=note_anchor,
        )


def _add_table(
    slide,
    rows: list[list[str]],
    alignments: list[str],
    left: float,
    top: float,
    layout: TableLayout,
    workspace: Workspace,
    *,
    content_aware: bool = False,
):
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    font_size = table_font_size(theme)
    total_width = sum(layout.col_widths)
    shape = slide.shapes.add_table(
        len(rows), len(rows[0]), Inches(left), Inches(top), Inches(total_width), Inches(layout.total_height)
    )
    table = shape.table
    for col, width in zip(table.columns, layout.col_widths):
        col.width = Inches(width)
    alignments_map = {
        "left": PP_ALIGN.LEFT,
        "center": PP_ALIGN.CENTER,
        "right": PP_ALIGN.RIGHT,
    }
    for r, row in enumerate(rows):
        table.rows[r].height = Inches(layout.row_heights[r])
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.08)
            vertical_margin = 0.08 if content_aware else 0.04
            cell.margin_top = cell.margin_bottom = Inches(vertical_margin)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = _rgb(colors["accent"])
                fg = _rgb(colors["on_accent"])
                bold = True
            else:
                fill = colors["background"] if r % 2 == 0 else colors["surface"]
                cell.fill.fore_color.rgb = _rgb(fill)
                fg = _rgb(colors["text"])
                bold = False
            frame = cell.text_frame
            frame.word_wrap = True
            paragraph = frame.paragraphs[0]
            paragraph.alignment = alignments_map.get(alignments[c], PP_ALIGN.LEFT)
            for seg_text, seg_bold in parse_inline(value):
                run = paragraph.add_run()
                run.text = seg_text
                _set_font(run, fonts["body"], font_size, fg, bold=bold or seg_bold)
    return shape


def _default_chart_number_format(spec: ChartData) -> str:
    base = "0" + ("." + "0" * spec.decimals if spec.decimals else "")
    if spec.percent:
        base += '"%"'
    return base


def _set_axis_title(axis, text: str, fonts: dict[str, Any], sizes: dict[str, Any], colors: dict[str, Any]) -> None:
    if not text.strip():
        return
    axis.has_title = True
    text_frame = axis.axis_title.text_frame
    text_frame.text = text.strip()
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.name = fonts["body"]
            run.font.size = Pt(float(sizes["small"]))
            run.font.color.rgb = _rgb(colors["muted"])


def _add_chart(slide, data: Slide, left: float, top: float, width: float, height: float, workspace: Workspace):
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    spec = parse_chart_data_spec(data.body)
    categories, series_data = spec.categories, spec.series
    chart_data = CategoryChartData()
    chart_data.categories = categories
    for name, values in series_data:
        chart_data.add_series(name, values)
    kind = str(data.value("chart", "bar"))
    chart_type = XL_CHART_TYPE.COLUMN_CLUSTERED if kind == "bar" else XL_CHART_TYPE.LINE_MARKERS
    graphic = slide.shapes.add_chart(
        chart_type, Inches(left), Inches(top), Inches(width), Inches(height), chart_data
    )
    chart = graphic.chart
    chart.has_title = False
    chart.has_legend = len(series_data) > 1
    if chart.has_legend:
        chart.legend.include_in_layout = False
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.font.size = Pt(float(sizes["small"]))
    chart.font.size = Pt(float(sizes["small"]))
    chart.font.name = fonts["body"]
    highlight = str(data.value("highlight", "") or "").strip()
    if highlight:
        neutral = _rgb(colors["muted"])
        accent_rgb = _rgb(colors["accent"])
        for series in chart.series:
            if kind == "bar":
                series.format.fill.solid()
                series.format.fill.fore_color.rgb = neutral
            else:
                series.format.line.color.rgb = neutral
                series.format.line.width = Pt(2.5)
            for idx, point in enumerate(series.points):
                if idx < len(categories) and categories[idx] == highlight:
                    if kind == "bar":
                        point.format.fill.solid()
                        point.format.fill.fore_color.rgb = accent_rgb
                    else:
                        point.format.line.color.rgb = accent_rgb
                        point.format.fill.solid()
                        point.format.fill.fore_color.rgb = accent_rgb
                        point.marker.format.fill.solid()
                        point.marker.format.fill.fore_color.rgb = accent_rgb
                        point.marker.format.line.color.rgb = accent_rgb
    else:
        palette = colors.get("series") or [colors["accent"]]
        for index, series in enumerate(chart.series):
            color = _rgb(palette[index % len(palette)])
            if kind == "bar":
                series.format.fill.solid()
                series.format.fill.fore_color.rgb = color
            else:
                series.format.line.color.rgb = color
                series.format.line.width = Pt(2.5)
    plot = chart.plots[0]
    try:
        if kind == "bar":
            plot.gap_width = 70
    except Exception:
        pass
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.font.size = Pt(float(sizes["small"]) + 1)
    labels.font.bold = True
    labels.font.name = fonts["body"]
    labels.font.color.rgb = _rgb(colors["text"])
    number_format = str(data.value("number_format", "") or "").strip()
    labels.number_format = number_format or _default_chart_number_format(spec)
    labels.number_format_is_linked = False
    labels.position = XL_LABEL_POSITION.OUTSIDE_END if kind == "bar" else XL_LABEL_POSITION.ABOVE

    x_label = str(data.value("x_label", "") or "").strip()
    y_label = str(data.value("y_label", "") or "").strip()
    unit = str(data.value("unit", "") or "").strip()
    if y_label and unit:
        y_title = f"{y_label}（{unit}）"
    elif y_label:
        y_title = y_label
    elif unit:
        y_title = f"单位：{unit}"
    else:
        y_title = ""
    _set_axis_title(chart.category_axis, x_label, fonts, sizes, colors)
    _set_axis_title(chart.value_axis, y_title, fonts, sizes, colors)
    return graphic


def _add_scrim(slide, left: float, top: float, width: float, height: float, color: RGBColor, opacity: float):
    shape = _add_rect(slide, left, top, width, height, color)
    if opacity < 1.0:
        solid = shape._element.spPr.find(qn("a:solidFill"))
        if solid is not None:
            srgb = solid.find(qn("a:srgbClr"))
            if srgb is not None:
                alpha = etree.SubElement(srgb, qn("a:alpha"))
                alpha.set("val", str(int(round(opacity * 100000))))
    return shape


def _add_marker(slide, left: float, top: float, size: float, label: str, color: RGBColor, text_color: RGBColor, font_name: str, size_pt: float):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(top), Inches(size), Inches(size))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    frame = shape.text_frame
    frame.word_wrap = False
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = label
    _set_font(run, font_name, size_pt, text_color, bold=True)
    return shape


def _add_picture(
    slide,
    path: Path,
    placement: ImagePlacement,
    *,
    alt: str,
    border: RGBColor | None = None,
):
    picture = slide.shapes.add_picture(
        str(path),
        Inches(placement.left),
        Inches(placement.top),
        Inches(placement.width),
        Inches(placement.height),
    )
    if placement.crop_left:
        picture.crop_left = placement.crop_left
    if placement.crop_top:
        picture.crop_top = placement.crop_top
    if placement.crop_right:
        picture.crop_right = placement.crop_right
    if placement.crop_bottom:
        picture.crop_bottom = placement.crop_bottom
    if border is not None:
        picture.line.color.rgb = border
        picture.line.width = Pt(0.75)
    if alt.strip():
        picture._element.nvPicPr.cNvPr.set("descr", alt.strip())
    return picture


def _add_image_header(slide, data: Slide, geometry: Geometry, workspace: Workspace) -> None:
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    v1 = is_visual_v1(theme)
    _add_rect(slide, geometry.margin_x, 0.4, 0.6, 0.06, _rgb(colors["accent"]))
    _add_text(
        slide,
        geometry.margin_x,
        geometry.title_top,
        geometry.content_w,
        geometry.title_h if v1 else IMAGE_HEADER_TITLE_H,
        data.title,
        font_name=fonts["heading"],
        size=float(sizes["title"]),
        color=_rgb(colors["text"]),
        bold=True,
        anchor=MSO_ANCHOR.BOTTOM if v1 else None,
        line_spacing=1.0,
    )
    _add_text(
        slide,
        geometry.margin_x,
        geometry.claim_top if v1 else IMAGE_HEADER_CLAIM_TOP,
        geometry.content_w,
        geometry.claim_h if v1 else IMAGE_HEADER_CLAIM_H,
        data.claim,
        font_name=fonts["body"],
        size=float(sizes["subtitle"]),
        color=_rgb(colors["muted"]),
        line_spacing=1.15,
    )


def _add_claim_slot(slide, claim: str, geometry: Geometry, workspace: Workspace) -> None:
    if not is_visual_v1(workspace.theme) or not claim.strip() or geometry.claim_h <= 0:
        return
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    _add_text(
        slide,
        geometry.margin_x,
        geometry.claim_top,
        geometry.content_w,
        geometry.claim_h,
        claim,
        font_name=fonts["body"],
        size=float(sizes["subtitle"]),
        color=_rgb(colors["muted"]),
        line_spacing=1.15,
    )


def _add_visual_footer(
    slide,
    footer: str,
    top: float,
    geometry: Geometry,
    workspace: Workspace,
    *,
    left: float | None = None,
    width: float | None = None,
    height: float | None = None,
) -> None:
    if not footer.strip():
        return
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    _add_text(
        slide,
        geometry.margin_x if left is None else left,
        top,
        geometry.content_w if width is None else width,
        VISUAL_FOOTER_H if height is None else height,
        footer,
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=_rgb(colors["muted"]),
        align=PP_ALIGN.CENTER,
        line_spacing=1.15,
    )


def _add_header(
    slide,
    title: str,
    geometry: Geometry,
    workspace: Workspace,
    claim: str = "",
) -> None:
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    _add_rect(slide, geometry.margin_x, 0.4, 0.6, 0.06, _rgb(colors["accent"]))
    _add_text(
        slide,
        geometry.margin_x,
        geometry.title_top,
        geometry.content_w,
        geometry.title_h,
        title,
        font_name=fonts["heading"],
        size=float(sizes["title"]),
        color=_rgb(colors["text"]),
        bold=True,
        anchor=MSO_ANCHOR.BOTTOM,
        line_spacing=1.05,
    )
    if is_visual_v1(theme):
        _add_claim_slot(slide, claim, geometry, workspace)


def _add_footer(
    slide,
    page_label: str | None,
    geometry: Geometry,
    workspace: Workspace,
    *,
    on_dark: bool = False,
) -> None:
    if not page_label:
        return
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    deck_title = workspace.config.title or workspace.config.name
    footer_color = _rgb(colors["on_section"] if on_dark else colors["muted"])
    _add_text(
        slide,
        geometry.margin_x,
        geometry.footer_y,
        geometry.content_w * 0.78,
        0.3,
        deck_title,
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=footer_color,
    )
    _add_text(
        slide,
        geometry.margin_x + geometry.content_w * 0.78,
        geometry.footer_y,
        geometry.content_w * 0.22,
        0.3,
        page_label,
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=footer_color,
        align=PP_ALIGN.RIGHT,
    )


def _render_slide(
    prs,
    data: Slide,
    workspace: Workspace,
    geometry: Geometry,
    page_label: str | None,
) -> None:
    theme = workspace.theme
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    text_color = _rgb(colors["text"])
    muted = _rgb(colors["muted"])
    accent = _rgb(colors["accent"])

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(colors["background"])

    kind = data.type
    v1 = is_visual_v1(theme)
    composition = get_composition_role(theme, data.value("composition_role")) if v1 else None
    image_role = get_image_role(theme, data.value("image_role")) if v1 else None
    manifest_entries = load_asset_manifest(workspace.root)[0] if v1 else None
    if v1:
        geometry = slide_geometry(geometry, kind, composition, sizes)

    def v1_fit(default: str = "contain") -> str:
        if image_role is not None:
            return str(image_role.get("fit", default))
        return default

    def v1_focus(raw_image: str) -> str:
        return manifest_focus(workspace.root, manifest_entries, raw_image, default="center")

    def v1_border() -> RGBColor | None:
        if image_role is not None and image_role.get("frame") == "border":
            return _rgb(colors["border"])
        return None

    def footer_h_for(footer: str, width: float) -> float:
        if v1:
            return visual_footer_height(
                footer,
                width=width,
                font_pt=float(sizes["small"]),
                line_factor=1.15,
            )
        return visual_footer_height(footer)

    def footer_text_for(footer: str, width: float) -> float:
        if v1:
            return visual_footer_text_height(
                footer, width, float(sizes["small"]), line_factor=1.15
            )
        return VISUAL_FOOTER_H
    if kind == "title":
        _add_rect(slide, 0, 0, 0.18, geometry.slide_h, accent)
        _add_text(
            slide,
            geometry.margin_x + 0.2,
            2.0,
            geometry.content_w - 0.2,
            1.9,
            data.title,
            font_name=fonts["heading"],
            size=float(sizes["section"]),
            color=text_color,
            bold=True,
            anchor=MSO_ANCHOR.BOTTOM,
            line_spacing=1.05,
        )
        subtitle = data.subtitle or workspace.config.title
        if subtitle:
            _add_text(
                slide,
                geometry.margin_x + 0.2,
                4.1,
                geometry.content_w - 0.2,
                0.9,
                subtitle,
                font_name=fonts["body"],
                size=float(sizes["subtitle"]),
                color=muted,
            )
        meta_line = " · ".join(part for part in (workspace.config.author, f"{workspace.config.duration_min} 分钟" if workspace.config.duration_min else "") if part)
        if meta_line:
            _add_text(
                slide,
                geometry.margin_x + 0.2,
                geometry.footer_y,
                geometry.content_w - 0.2,
                0.3,
                meta_line,
                font_name=fonts["body"],
                size=float(sizes["small"]),
                color=muted,
            )

    elif kind == "section":
        dark = data.dark
        if dark:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = _rgb(colors["section_bg"])
            title_color = _rgb(colors["on_section"])
            subtitle_color = _rgb(colors["on_section"])
        else:
            title_color = text_color
            subtitle_color = muted
        _add_rect(slide, geometry.margin_x, geometry.title_top + 0.25, 1.0, 0.1, accent)
        _add_text(
            slide,
            geometry.margin_x,
            geometry.title_top + 0.5,
            geometry.content_w,
            1.6,
            data.title,
            font_name=fonts["heading"],
            size=float(sizes["section"]),
            color=title_color,
            bold=True,
            line_spacing=1.05,
        )
        if data.subtitle:
            _add_text(
                slide,
                geometry.margin_x,
                geometry.title_top + 2.1,
                geometry.content_w,
                0.8,
                data.subtitle,
                font_name=fonts["body"],
                size=float(sizes["subtitle"]),
                color=subtitle_color,
            )
        _add_footer(slide, page_label, geometry, workspace, on_dark=dark)

    elif kind == "bullets":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        _add_bullets(
            slide,
            geometry.margin_x,
            geometry.content_top,
            geometry.content_w,
            geometry.content_h,
            parse_bullets(data.body),
            font_name=fonts["body"],
            size=float(sizes["body"]),
            color=text_color,
            min_font_pt=workspace.config.min_font_pt,
        )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "statement":
        _add_rect(slide, geometry.margin_x, 0.4, 0.6, 0.06, accent)
        _add_text(
            slide,
            geometry.margin_x,
            2.4,
            geometry.content_w,
            2.6,
            data.title,
            font_name=fonts["heading"],
            size=float(sizes["statement"]),
            color=text_color,
            bold=True,
            align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE,
            line_spacing=1.2,
        )
        if data.body:
            _add_text(
                slide,
                geometry.margin_x,
                5.3,
                geometry.content_w,
                1.2,
                data.body,
                font_name=fonts["body"],
                size=float(sizes["body"]),
                color=muted,
                align=PP_ALIGN.CENTER,
                inline=True,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "big_number":
        _add_header(slide, data.title or str(data.value("label")), geometry, workspace, claim=data.claim)
        shift = geometry.content_top - 1.95 if v1 else 0.0
        _add_metric_block(
            slide,
            geometry.margin_x,
            geometry.content_w,
            value=str(data.value("value")),
            value_top=1.9 + shift,
            value_h=1.7,
            value_size=float(sizes["metric"]),
            label=str(data.value("label") or data.title),
            label_top=3.75 + shift,
            label_h=0.9,
            label_size=float(sizes["label"]),
            note=data.body,
            note_top=4.8 + shift,
            note_h=1.4,
            note_size=float(sizes["body"]),
            value_color=accent,
            label_color=text_color,
            note_color=muted,
            fonts=fonts,
        )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "quote":
        _add_header(slide, data.title or "引述", geometry, workspace)
        _add_rect(slide, geometry.margin_x, 2.1, 0.08, 3.0, accent)
        quote_text = str(data.value("quote") or data.title)
        _add_text(
            slide,
            geometry.margin_x + 0.4,
            2.0,
            geometry.content_w - 0.4,
            3.2,
            quote_text,
            font_name=fonts["heading"],
            size=float(sizes["statement"]),
            color=text_color,
            line_spacing=1.3,
        )
        attribution = str(data.value("attribution", "") or "")
        if attribution:
            _add_text(
                slide,
                geometry.margin_x + 0.4,
                5.4,
                geometry.content_w - 0.4,
                0.5,
                f"- {attribution}",
                font_name=fonts["body"],
                size=float(sizes["body"]),
                color=muted,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "two_column":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        sections = parse_sections(data.body)
        if v1:
            ratio, _ratio_error = two_column_ratio(composition)
            if ratio is None:
                ratio = 50.0
            variant = str((composition or {}).get("surface", "plain"))
        else:
            ratio, variant = two_column_settings(data)
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_h_for(footer, geometry.content_w) if footer else 0.0
        available_h = max(geometry.content_h - footer_h, 0.5)
        if ratio == 50.0 and variant == "plain":
            columns = [
                (
                    geometry.margin_x + i * (geometry.column_w + geometry.column_gap),
                    geometry.column_w,
                )
                for i in range(len(sections))
            ]
        else:
            split = split_layout(geometry, ratio)
            columns = [(split.first_x, split.first_w), (split.second_x, split.second_w)]
        for i, (heading, body) in enumerate(sections):
            x, col_w = columns[i]
            if variant == "panel":
                _add_card(slide, x, geometry.content_top, col_w, available_h, geometry, workspace)
                inner_x = x + geometry.card_padding
                inner_top = geometry.content_top + geometry.card_padding
                inner_w = max(col_w - 2 * geometry.card_padding, 0.1)
                inner_h = max(available_h - 2 * geometry.card_padding, 0.1)
                _add_text(
                    slide,
                    inner_x,
                    inner_top,
                    inner_w,
                    0.55,
                    heading,
                    font_name=fonts["heading"],
                    size=float(sizes["subtitle"]),
                    color=accent,
                    bold=True,
                )
                _add_bullets(
                    slide,
                    inner_x,
                    inner_top + 0.65,
                    inner_w,
                    max(inner_h - 0.65, 0.2),
                    parse_bullets(body),
                    font_name=fonts["body"],
                    size=float(sizes["column"]),
                    color=text_color,
                    min_font_pt=workspace.config.min_font_pt,
                )
            else:
                _add_text(
                    slide,
                    x,
                    geometry.content_top,
                    col_w,
                    0.55,
                    heading,
                    font_name=fonts["heading"],
                    size=float(sizes["subtitle"]),
                    color=accent,
                    bold=True,
                )
                _add_bullets(
                    slide,
                    x,
                    geometry.content_top + 0.65,
                    col_w,
                    available_h - 0.65,
                    parse_bullets(body),
                    font_name=fonts["body"],
                    size=float(sizes["column"]),
                    color=text_color,
                    min_font_pt=workspace.config.min_font_pt,
                )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + available_h + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "table":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        rows, alignments = parse_table_with_alignment(data.body)
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        )
        available_h = geometry.content_h - footer_h_for(footer, geometry.content_w)
        table_layout = estimate_table_layout(
            rows,
            geometry.content_w,
            table_font_size(workspace.theme),
            available_h,
            content_aware=v1,
        )
        _add_table(
            slide,
            rows,
            alignments,
            geometry.margin_x,
            geometry.content_top,
            table_layout,
            workspace,
            content_aware=v1,
        )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + table_layout.total_height + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "image":
        if data.title:
            _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        elif v1:
            _add_claim_slot(slide, data.claim, geometry, workspace)
        image_path = Path(str(data.value("image")))
        if not image_path.is_absolute():
            image_path = workspace.root / image_path
        with Image.open(image_path) as image:
            pixel_w, pixel_h = image.size
        caption = str(data.value("caption", "") or "")
        footer = visual_footer_text(caption, str(data.value("source", "") or ""))
        raw_image = str(data.value("image") or "")
        if v1:
            fit = v1_fit("contain")
            focus = v1_focus(raw_image)
        else:
            fit, focus = image_fit_focus(data)
        placement, footer_top = single_image_layout(
            geometry,
            pixel_w,
            pixel_h,
            has_header=bool(data.title),
            footer_h=footer_h_for(footer, geometry.content_w),
            fit=fit,
            focus=focus,
        )
        alt = str(data.value("alt", "") or caption).strip()
        _add_picture(slide, image_path, placement, alt=alt, border=v1_border() if v1 else None)
        if footer:
            _add_visual_footer(
                slide,
                footer,
                footer_top,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "image_full":
        image_path = Path(str(data.value("image")))
        if not image_path.is_absolute():
            image_path = workspace.root / image_path
        with Image.open(image_path) as image:
            pixel_w, pixel_h = image.size
        raw_image = str(data.value("image") or "")
        caption = str(data.value("caption", "") or "")
        source_text = str(data.value("source", "") or "")
        alt = str(data.value("alt", "") or caption).strip()
        on_scrim = _rgb(colors["on_scrim"])
        if v1:
            focus = v1_focus(raw_image)
            placement = image_placement(
                0,
                0,
                geometry.slide_w,
                geometry.slide_h,
                pixel_w,
                pixel_h,
                fit="cover",
                focus=focus,
            )
            _add_picture(slide, image_path, placement, alt=alt)
            overlay = (image_role or {}).get("overlay") or {}
            opacity = float(overlay.get("opacity", 0.0))
            if opacity > 0:
                _add_scrim(
                    slide,
                    0,
                    0,
                    geometry.slide_w,
                    geometry.slide_h,
                    _rgb(colors["scrim"]),
                    opacity,
                )
            focal_side = str((composition or {}).get("focal_side", "left"))
            if focal_side not in {"left", "right", "center"}:
                focal_side = "left"
            full_claim_h = claim_slot_height(float(sizes["subtitle"]), lines=2, line_factor=1.15)
            layout = full_bleed_layout(
                geometry,
                focal_side=focal_side,
                title=data.title,
                claim=data.claim,
                caption=caption,
                source=source_text,
                title_pt=float(sizes["title"]),
                claim_pt=float(sizes["subtitle"]),
                small_pt=float(sizes["small"]),
                claim_h=full_claim_h,
                title_max_lines=2,
                claim_max_lines=2,
            )
            align_enum = PP_ALIGN.CENTER if focal_side == "center" else PP_ALIGN.LEFT
            if layout.title is not None:
                _add_text(
                    slide,
                    layout.title.x,
                    layout.title.y,
                    layout.title.w,
                    layout.title.h,
                    data.title,
                    font_name=fonts["heading"],
                    size=float(sizes["title"]),
                    color=on_scrim,
                    bold=True,
                    align=align_enum,
                    line_spacing=1.05,
                )
            _add_text(
                slide,
                layout.claim.x,
                layout.claim.y,
                layout.claim.w,
                layout.claim.h,
                data.claim,
                font_name=fonts["body"],
                size=float(sizes["subtitle"]),
                color=on_scrim,
                bold=True,
                align=align_enum,
                line_spacing=1.15,
            )
            if layout.footer is not None:
                _add_text(
                    slide,
                    layout.footer.x,
                    layout.footer.y,
                    layout.footer.w,
                    layout.footer.h,
                    layout.footer_text,
                    font_name=fonts["body"],
                    size=float(sizes["small"]),
                    color=on_scrim,
                    align=align_enum,
                    line_spacing=1.15,
                )
            return

        focus = image_fit_focus(data, default_fit="cover")[1]
        placement = image_placement(
            0,
            0,
            geometry.slide_w,
            geometry.slide_h,
            pixel_w,
            pixel_h,
            fit="cover",
            focus=focus,
        )
        _add_picture(slide, image_path, placement, alt=alt)
        opacity = image_scrim(data)
        if opacity > 0:
            _add_scrim(
                slide,
                0,
                0,
                geometry.slide_w,
                geometry.slide_h,
                _rgb(colors["scrim"]),
                opacity,
            )
        align = image_align(data)
        align_enum = PP_ALIGN.CENTER if align == "center" else PP_ALIGN.LEFT
        if data.title:
            _add_text(
                slide,
                geometry.margin_x,
                full_bleed_title_top(geometry),
                geometry.content_w,
                FULL_TITLE_H,
                data.title,
                font_name=fonts["heading"],
                size=float(sizes["title"]),
                color=on_scrim,
                bold=True,
                align=align_enum,
                anchor=MSO_ANCHOR.BOTTOM,
                line_spacing=1.05,
            )
        _add_text(
            slide,
            geometry.margin_x,
            full_bleed_claim_top(geometry),
            geometry.content_w,
            FULL_CLAIM_H,
            data.claim,
            font_name=fonts["heading"],
            size=float(sizes["statement"]),
            color=on_scrim,
            bold=True,
            align=align_enum,
            anchor=MSO_ANCHOR.MIDDLE,
            line_spacing=1.2,
        )
        footer = visual_footer_text(caption, source_text)
        if footer:
            _add_text(
                slide,
                geometry.margin_x,
                full_bleed_footer_top(geometry),
                geometry.content_w,
                VISUAL_FOOTER_H,
                footer,
                font_name=fonts["body"],
                size=float(sizes["small"]),
                color=on_scrim,
                align=align_enum,
            )

    elif kind == "image_grid":
        _add_image_header(slide, data, geometry, workspace)
        if v1:
            items = image_grid_items(data, legacy_visual=False)
            columns = grid_columns_for_density(composition, len(items))
        else:
            items = image_grid_items(data)
            columns = image_grid_columns(data, items)
        source_text = str(data.value("source", "") or "")
        footer = visual_footer_text("", source_text)
        footer_h = footer_h_for(footer, geometry.content_w)
        mode, _ = grid_sources_mode(items, source_text)
        if mode is None:
            mode = "item" if any(item.source for item in items) else "slide"
        caption_texts = [
            grid_item_caption(item, mode) if v1 else item.caption for item in items
        ]
        layout = image_grid_layout(
            geometry,
            len(items),
            columns,
            footer_h,
            has_captions=any(caption_texts),
        )
        for item_index, item in enumerate(items):
            image_path = Path(item.path)
            if not image_path.is_absolute():
                image_path = workspace.root / image_path
            with Image.open(image_path) as image:
                pixel_w, pixel_h = image.size
            cell_left = layout.cell_left(geometry, item_index)
            cell_top = layout.cell_top(geometry, item_index)
            focus = v1_focus(item.path) if v1 else item.focus
            placement = image_placement(
                cell_left,
                cell_top,
                layout.cell_w,
                layout.image_h,
                pixel_w,
                pixel_h,
                fit="cover",
                focus=focus,
            )
            caption_text = caption_texts[item_index]
            _add_picture(
                slide,
                image_path,
                placement,
                alt=item.alt or caption_text,
                border=v1_border() if v1 else _rgb(colors["border"]),
            )
            if caption_text:
                _add_text(
                    slide,
                    cell_left,
                    cell_top + layout.image_h + GRID_CAPTION_GAP,
                    layout.cell_w,
                    GRID_CAPTION_H,
                    caption_text,
                    font_name=fonts["body"],
                    size=float(sizes["small"]),
                    color=muted,
                    line_spacing=1.15,
                )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + geometry.content_h - footer_h + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "image_annotate":
        _add_image_header(slide, data, geometry, workspace)
        image_path = Path(str(data.value("image")))
        if not image_path.is_absolute():
            image_path = workspace.root / image_path
        with Image.open(image_path) as image:
            pixel_w, pixel_h = image.size
        caption = str(data.value("caption", "") or "")
        source_text = str(data.value("source", "") or "")
        footer = visual_footer_text(caption, source_text)
        footer_h = footer_h_for(footer, geometry.content_w)
        layout = annotate_layout(geometry, footer_h)
        if v1:
            fit = v1_fit("contain")
            focus = v1_focus(str(data.value("image") or ""))
        else:
            fit, focus = image_fit_focus(data)
        placement = image_placement(
            layout.split.first_x,
            geometry.content_top,
            layout.split.first_w,
            layout.available_h,
            pixel_w,
            pixel_h,
            fit=fit,
            focus=focus,
        )
        alt = str(data.value("alt", "") or caption).strip()
        _add_picture(slide, image_path, placement, alt=alt, border=v1_border() if v1 else None)
        annotations = image_annotations(data)
        body_size = float(sizes["body"])
        badge_size = float(min(sizes["small"], 14))
        texts = [item.text for item in annotations]
        row_tops = annotate_legend_tops(
            [item.y for item in annotations],
            texts,
            layout.text_width,
            body_size,
            placement_top=placement.top,
            placement_height=placement.height,
            content_top=geometry.content_top,
            available_h=layout.available_h,
            item_gap=layout.item_gap,
        )
        for annotation_index, item in enumerate(annotations):
            row_h = annotate_item_height(item.text, layout.text_width, body_size)
            row_top = row_tops[annotation_index]
            marker_x = placement.left + item.x * placement.width
            marker_y = placement.top + item.y * placement.height
            _add_marker(
                slide,
                marker_x - layout.badge_d / 2,
                marker_y - layout.badge_d / 2,
                layout.badge_d,
                item.label,
                accent,
                _rgb(colors["on_accent"]),
                fonts["body"],
                badge_size,
            )
            _add_marker(
                slide,
                layout.split.second_x,
                annotate_marker_top(row_top, body_size, layout.badge_d),
                layout.badge_d,
                item.label,
                accent,
                _rgb(colors["on_accent"]),
                fonts["body"],
                badge_size,
            )
            _add_text(
                slide,
                layout.split.second_x + layout.text_gap,
                row_top,
                layout.text_width,
                row_h,
                item.text,
                font_name=fonts["body"],
                size=body_size,
                color=text_color,
                line_spacing=1.35,
            )

        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + layout.available_h + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "chart":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        )
        available_h = geometry.content_h - footer_h_for(footer, geometry.content_w)
        _add_chart(
            slide,
            data,
            geometry.margin_x,
            geometry.content_top,
            geometry.content_w,
            available_h,
            workspace,
        )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + available_h + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "image_text":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        if v1:
            focal = str((composition or {}).get("focal_side", "left"))
            side = focal if focal in {"left", "right"} else "left"
            ratio = image_text_ratio(composition)
        else:
            side, ratio = image_text_settings(data)
        left_ratio = ratio if side == "left" else 100 - ratio
        split = split_layout(geometry, left_ratio)
        if side == "left":
            image_x, image_w = split.first_x, split.first_w
            text_x, text_w = split.second_x, split.second_w
        else:
            text_x, text_w = split.first_x, split.first_w
            image_x, image_w = split.second_x, split.second_w
        image_path = Path(str(data.value("image")))
        if not image_path.is_absolute():
            image_path = workspace.root / image_path
        with Image.open(image_path) as image:
            pixel_w, pixel_h = image.size
        caption = str(data.value("caption", "") or "")
        footer = visual_footer_text(caption, str(data.value("source", "") or ""))
        container_top = geometry.content_top
        container_h = min(IMAGE_TEXT_IMAGE_H, geometry.content_h)
        if footer.strip():
            caption_h = footer_text_for(footer, image_w)
            caption_gap = VISUAL_FOOTER_GAP
        else:
            caption_h = 0.0
            caption_gap = 0.0
        if v1:
            fit = v1_fit("contain")
            focus = v1_focus(str(data.value("image") or ""))
        else:
            fit, focus = image_fit_focus(data)
        placement, caption_top = image_text_placement(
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
        alt = str(data.value("alt", "") or caption).strip()
        _add_picture(slide, image_path, placement, alt=alt, border=v1_border() if v1 else None)
        if footer:
            _add_text(
                slide,
                image_x,
                caption_top,
                image_w,
                caption_h,
                footer,
                font_name=fonts["body"],
                size=float(sizes["small"]),
                color=muted,
                align=PP_ALIGN.LEFT if v1 else PP_ALIGN.CENTER,
                line_spacing=1.15,
            )
        _add_bullets(
            slide,
            text_x,
            placement.top if v1 else container_top,
            text_w,
            placement.height if v1 else container_h,
            parse_bullets(data.body),
            font_name=fonts["body"],
            size=float(sizes["body"]),
            color=text_color,
            min_font_pt=workspace.config.min_font_pt,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "cards":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        sections = parse_sections(data.body)
        if v1:
            columns = max(len(sections), 1)
            row_layout = str((composition or {}).get("flow", "horizontal")) == "vertical"
        else:
            columns = card_columns(data)
            row_layout = False
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_h_for(footer, geometry.content_w) if footer else 0.0
        if row_layout:
            rows = card_row_layout(geometry, max(len(sections), 1), footer_h=footer_h)
            inner_full_w = max(rows.card_w - 2 * rows.padding_h, 0.5)
            for i, (heading, body) in enumerate(sections):
                heading = heading.strip()
                body = body.strip()
                top = rows.top(geometry, i)
                _add_card(
                    slide,
                    geometry.margin_x,
                    top,
                    rows.card_w,
                    rows.card_h,
                    geometry,
                    workspace,
                    row=True,
                )
                inner_left = geometry.margin_x + rows.padding_h
                inner_top = top + rows.padding_v
                if heading:
                    _add_text(
                        slide,
                        inner_left,
                        inner_top,
                        rows.heading_w,
                        rows.inner_h,
                        heading,
                        font_name=fonts["heading"],
                        size=float(sizes["subtitle"]),
                        color=text_color,
                        bold=True,
                        anchor=MSO_ANCHOR.MIDDLE,
                        line_spacing=1.15,
                    )
                if body:
                    body_left = inner_left + (rows.heading_w + rows.column_gap if heading else 0.0)
                    body_w = rows.body_w if heading else inner_full_w
                    if is_bullet_body(body):
                        _add_bullets(
                            slide,
                            body_left,
                            inner_top,
                            body_w,
                            rows.inner_h,
                            parse_bullets(body),
                            font_name=fonts["body"],
                            size=float(sizes["column"]),
                            color=muted,
                            min_font_pt=workspace.config.min_font_pt,
                            anchor=MSO_ANCHOR.MIDDLE,
                        )
                    else:
                        _add_text(
                            slide,
                            body_left,
                            inner_top,
                            body_w,
                            rows.inner_h,
                            body,
                            font_name=fonts["body"],
                            size=float(sizes["column"]),
                            color=muted,
                            anchor=MSO_ANCHOR.MIDDLE,
                            line_spacing=1.35,
                        )
        else:
            layout = card_grid_layout(geometry, columns, footer_h=footer_h)
        if not row_layout:
            card_heading_gap = CARD_HEADING_GAP * (density_factor(composition) if v1 else 1.0)
            for i, (heading, body) in enumerate(sections[:columns]):
                heading = heading.strip()
                body = body.strip()
                left = layout.left(geometry, i)
                top = geometry.content_top
                _add_card(slide, left, top, layout.card_w, layout.card_h, geometry, workspace)
                inner_left = left + layout.padding
                inner_top = top + layout.padding
                heading_h = 0.0
                if heading:
                    heading_h = estimate_paragraph_height(
                        heading,
                        layout.inner_w,
                        float(sizes["subtitle"]),
                        line_factor=1.15,
                    )
                    _add_text(
                        slide,
                        inner_left,
                        inner_top,
                        layout.inner_w,
                        heading_h,
                        heading,
                        font_name=fonts["heading"],
                        size=float(sizes["subtitle"]),
                        color=text_color,
                        bold=True,
                        line_spacing=1.15,
                    )
                if body:
                    gap = card_heading_gap if heading else 0.0
                    body_top = inner_top + heading_h + gap
                    body_h = max(layout.inner_h - heading_h - gap, 0.2)
                    if is_bullet_body(body):
                        _add_bullets(
                            slide,
                            inner_left,
                            body_top,
                            layout.inner_w,
                            body_h,
                            parse_bullets(body),
                            font_name=fonts["body"],
                            size=float(sizes["column"]),
                            color=muted,
                            min_font_pt=workspace.config.min_font_pt,
                        )
                    else:
                        _add_text(
                            slide,
                            inner_left,
                            body_top,
                            layout.inner_w,
                            body_h,
                            body,
                            font_name=fonts["body"],
                            size=float(sizes["column"]),
                            color=muted,
                            line_spacing=1.35,
                        )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top
                + max(geometry.content_h - footer_h, 0.5)
                + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "process":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        steps = parse_process_steps(data.body)
        if v1:
            direction = str((composition or {}).get("flow", "horizontal"))
            if direction not in {"horizontal", "vertical"}:
                direction = "horizontal"
        else:
            direction = process_direction(data)
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_h_for(footer, geometry.content_w) if footer else 0.0
        layout = process_layout(geometry, len(steps), direction, footer_h=footer_h)
        process_note_size = max(float(sizes["body"]) - 2, workspace.config.min_font_pt)
        prepared: list[tuple[str, str, float, float]] = []
        for heading, note in steps:
            heading = heading.strip()
            note = note.strip()
            heading_h = estimate_paragraph_height(
                heading, layout.text_w, float(sizes["subtitle"]), line_factor=1.15
            ) if heading else 0.0
            note_h = estimate_paragraph_height(
                note, layout.text_w, process_note_size, line_factor=1.15
            ) if note else 0.0
            prepared.append((heading, note, heading_h, note_h))
        if direction == "vertical":
            row_h = layout.available_h
            dot_x = geometry.margin_x
            text_x = geometry.margin_x + PROCESS_DOT_D + 0.35
            rows: list[tuple[str, str, float, float, float]] = []
            for i, (heading, note, heading_h, note_h) in enumerate(prepared):
                row_top = geometry.content_top + i * row_h
                text_h = heading_h + (PROCESS_HEADING_GAP + note_h if note else 0.0)
                text_top = row_top + max((row_h - text_h) / 2, 0.0)
                rows.append((heading, note, heading_h, note_h, text_top))
            dot_tops = [
                text_top + max((heading_h - PROCESS_DOT_D) / 2, 0.0)
                for _, _, heading_h, _, text_top in rows
            ]
            if len(prepared) >= 2:
                first_center = dot_tops[0] + PROCESS_DOT_D / 2
                last_center = dot_tops[-1] + PROCESS_DOT_D / 2
                _add_connector(
                    slide,
                    dot_x + PROCESS_DOT_D / 2,
                    first_center,
                    max(last_center - first_center, 0.0),
                    vertical=True,
                    color=_rgb(colors["border"]),
                    thickness=PROCESS_CONNECTOR_PT,
                )
            for i, (heading, note, heading_h, note_h, text_top) in enumerate(rows):
                _add_dot(slide, dot_x, dot_tops[i], PROCESS_DOT_D, str(i + 1), workspace)
                if heading:
                    _add_text(
                        slide,
                        text_x,
                        text_top,
                        layout.text_w,
                        heading_h,
                        heading,
                        font_name=fonts["heading"],
                        size=float(sizes["subtitle"]),
                        color=text_color,
                        bold=True,
                        line_spacing=1.15,
                    )
                if note:
                    _add_text(
                        slide,
                        text_x,
                        text_top + heading_h + PROCESS_HEADING_GAP,
                        layout.text_w,
                        note_h,
                        note,
                        font_name=fonts["body"],
                        size=process_note_size,
                        color=muted,
                        line_spacing=1.15,
                    )
        else:
            group_heights = [
                PROCESS_DOT_D
                + PROCESS_DOT_GAP
                + heading_h
                + (PROCESS_HEADING_GAP + note_h if note else 0.0)
                for _, note, heading_h, note_h in prepared
            ]
            max_group_h = max(group_heights, default=0.0)
            group_top = geometry.content_top + max((geometry.content_h - max_group_h) / 2, 0.0)
            dot_top = group_top
            if len(prepared) >= 2:
                _add_connector(
                    slide,
                    geometry.margin_x + layout.node_w / 2,
                    dot_top + PROCESS_DOT_D / 2,
                    (len(prepared) - 1) * layout.node_w,
                    vertical=False,
                    color=_rgb(colors["border"]),
                    thickness=PROCESS_CONNECTOR_PT,
                )
            heading_top = dot_top + PROCESS_DOT_D + PROCESS_DOT_GAP
            for i, (heading, note, heading_h, note_h) in enumerate(prepared):
                center_x = geometry.margin_x + (i + 0.5) * layout.node_w
                _add_dot(slide, center_x - PROCESS_DOT_D / 2, dot_top, PROCESS_DOT_D, str(i + 1), workspace)
                text_left = center_x - layout.text_w / 2
                if heading:
                    _add_text(
                        slide,
                        text_left,
                        heading_top,
                        layout.text_w,
                        heading_h,
                        heading,
                        font_name=fonts["heading"],
                        size=float(sizes["subtitle"]),
                        color=text_color,
                        bold=True,
                        align=PP_ALIGN.CENTER,
                        line_spacing=1.15,
                    )
                if note:
                    _add_text(
                        slide,
                        text_left,
                        heading_top + heading_h + PROCESS_HEADING_GAP,
                        layout.text_w,
                        note_h,
                        note,
                        font_name=fonts["body"],
                        size=process_note_size,
                        color=muted,
                        align=PP_ALIGN.CENTER,
                        line_spacing=1.15,
                    )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top
                + max(geometry.content_h - footer_h, 0.5)
                + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "metrics":
        _add_header(slide, data.title, geometry, workspace, claim=data.claim)
        items = parse_metrics_items(data.body)
        footer = visual_footer_text(
            str(data.value("caption", "") or ""),
            str(data.value("source", "") or ""),
        )
        layout = metrics_layout(
            geometry,
            len(items),
            footer_h_for(footer, geometry.content_w),
            follow_label=v1,
        )
        note_size = metric_note_size(sizes, v1)
        for i, (value, label, note) in enumerate(items):
            left = layout.left(geometry, i)
            _add_metric_panel(
                slide,
                left,
                layout.block_top,
                layout.col_w,
                layout.block_h,
                layout.bar_w,
                geometry,
                workspace,
            )
            inner_left = left + layout.bar_w + layout.padding
            value_size, _ = fit_metric_value_font(
                value,
                layout.inner_w,
                float(sizes.get("metric", sizes["section"])),
                workspace.config.min_font_pt,
            )
            _add_metric_block(
                slide,
                inner_left,
                layout.inner_w,
                value=value,
                value_top=layout.value_top,
                value_h=layout.value_h,
                value_size=value_size,
                label=label,
                label_top=layout.label_top,
                label_h=layout.label_h,
                label_size=float(sizes["body"]),
                note=note,
                note_top=layout.note_top,
                note_h=layout.note_h,
                note_size=note_size,
                value_color=accent,
                label_color=text_color,
                note_color=muted,
                fonts=fonts,
                note_anchor=MSO_ANCHOR.TOP if v1 else MSO_ANCHOR.BOTTOM,
            )
        if footer:
            _add_visual_footer(
                slide,
                footer,
                geometry.content_top + layout.block_h + VISUAL_FOOTER_GAP,
                geometry,
                workspace,
                height=footer_text_for(footer, geometry.content_w) if v1 else None,
            )
        _add_footer(slide, page_label, geometry, workspace)

    elif kind == "closing":
        _add_rect(slide, geometry.margin_x, 2.3, 1.0, 0.1, accent)
        _add_text(
            slide,
            geometry.margin_x,
            2.55,
            geometry.content_w,
            1.8,
            data.title,
            font_name=fonts["heading"],
            size=float(sizes["section"]),
            color=text_color,
            bold=True,
            line_spacing=1.1,
        )
        if data.body:
            _add_text(
                slide,
                geometry.margin_x,
                4.5,
                geometry.content_w,
                1.4,
                data.body,
                font_name=fonts["body"],
                size=float(sizes["subtitle"]),
                color=muted,
            )
        _add_footer(slide, page_label, geometry, workspace)

    if data.notes:
        slide.notes_slide.notes_text_frame.text = data.notes
    return slide


def build_deck(workspace: Workspace) -> BuildResult:
    slides = load_slides(workspace)
    prs = Presentation()
    geometry = geometry_from_theme(workspace.theme)
    prs.slide_width = Inches(geometry.slide_w)
    prs.slide_height = Inches(geometry.slide_h)
    visible_count = sum(1 for data in slides if not data.hidden)
    labels: list[str | None] = []
    visible_position = 0
    for data in slides:
        if data.hidden:
            labels.append(None)
        else:
            visible_position += 1
            labels.append(f"{visible_position} / {visible_count}")
    for data, page_label in zip(slides, labels):
        slide = _render_slide(prs, data, workspace, geometry, page_label)
        if data.hidden:
            slide.element.set("show", "0")

    out_dir = workspace.root / workspace.config.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w.-]+", "-", workspace.config.name).strip("-") or "deck"
    out_path = out_dir / f"{safe_name}.pptx"
    prs.save(out_path)
    return BuildResult(path=out_path, slide_count=len(slides))
