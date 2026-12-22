"""Ticket #23 图片主导版式 storyboard 原型。

用现有 design-stage-deck 的主题 token 与示例图片 design-flow.png，
生成 image_full、image_grid、image_annotate 三张候选页，渲染为 PNG 供目检。
脚本不修改 deckkit 实现，只复用 deckkit.preview 的 PDF/PNG 渲染流程。
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
THEME_PATH = REPO / "examples" / "design-stage-deck" / "theme.yaml"
SOURCE_IMAGE = REPO / "examples" / "design-stage-deck" / "assets" / "design-flow.png"
BUILD_DIR = ROOT / "build"
RENDER_DIR = ROOT / "rendered"

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from deckkit.layout import (  # noqa: E402
    Geometry,
    geometry_from_theme,
    split_layout,
    visual_footer_height,
    visual_footer_text,
)
from deckkit.preview import render_preview  # noqa: E402

# 与 #20 约定的新增可选 token 默认值一致。
DEFAULT_SCRIM = "#111827"
DEFAULT_ON_SCRIM = "#FFFFFF"

CONTENT = {
    "title": "设计阶段按四步推进",
    "claim": "每一步都留下可核对的产物",
    "caption": "设计阶段四步流程示意",
    "source": "design-stage-deck 示例资产",
    "alt": "设计阶段四步流程图，四张卡片依次为确认输入、生成方向、写回主题与确认设计",
    "deck_label": "design-stage-deck 原型",
}


def rgb(value: str) -> RGBColor:
    raw = value.strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    return RGBColor(int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


def set_font(run, name: str, size: float, color: RGBColor, *, bold: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    latin = rpr.find(qn("a:latin"))
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rpr, qn("a:ea"))
    ea.set("typeface", name)
    if latin is not None:
        latin.addnext(ea)


def add_text(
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
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = text
    set_font(run, font_name, size, color, bold=bold)
    return box


def add_rich_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    segments: list[tuple[str, bool]],
    *,
    font_name: str,
    size: float,
    color: RGBColor,
    line_spacing: float = 1.3,
):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.line_spacing = line_spacing
    for text, bold in segments:
        run = paragraph.add_run()
        run.text = text
        set_font(run, font_name, size, color, bold=bold)
    return box


def add_rect(slide, left: float, top: float, width: float, height: float, color: RGBColor, *, opacity: float = 1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    if opacity < 1.0:
        solid_fill = shape.fill._xPr.find(qn("a:solidFill"))
        srgb = solid_fill.find(qn("a:srgbClr"))
        alpha = etree.SubElement(srgb, qn("a:alpha"))
        alpha.set("val", str(int(round(opacity * 100000))))
    return shape


def add_picture_contain(slide, path: Path, box: tuple[float, float, float, float], *, alt: str):
    left, top, width, height = box
    with Image.open(path) as image:
        pixel_w, pixel_h = image.size
    scale = min(width / pixel_w, height / pixel_h)
    draw_w = pixel_w * scale
    draw_h = pixel_h * scale
    draw_l = left + (width - draw_w) / 2
    draw_t = top + (height - draw_h) / 2
    picture = slide.shapes.add_picture(str(path), Inches(draw_l), Inches(draw_t), Inches(draw_w), Inches(draw_h))
    if alt:
        picture._element.nvPicPr.cNvPr.set("descr", alt)
    return (draw_l, draw_t, draw_w, draw_h), (0.0, 0.0, 0.0, 0.0)


def add_picture_cover(
    slide,
    path: Path,
    box: tuple[float, float, float, float],
    *,
    focus: str = "center",
    alt: str = "",
):
    left, top, width, height = box
    with Image.open(path) as image:
        pixel_w, pixel_h = image.size
    source_aspect = pixel_w / pixel_h
    target_aspect = width / height
    crop_left = crop_right = crop_top = crop_bottom = 0.0
    if target_aspect > source_aspect:
        overflow = 1.0 - source_aspect / target_aspect
        if focus == "top":
            crop_top = 0.0
        elif focus == "bottom":
            crop_top = overflow
        else:
            crop_top = overflow / 2.0
        crop_bottom = overflow - crop_top
    elif target_aspect < source_aspect:
        overflow = 1.0 - target_aspect / source_aspect
        if focus == "left":
            crop_left = 0.0
        elif focus == "right":
            crop_left = overflow
        else:
            crop_left = overflow / 2.0
        crop_right = overflow - crop_left
    picture = slide.shapes.add_picture(str(path), Inches(left), Inches(top), Inches(width), Inches(height))
    picture.crop_left = crop_left
    picture.crop_right = crop_right
    picture.crop_top = crop_top
    picture.crop_bottom = crop_bottom
    if alt:
        picture._element.nvPicPr.cNvPr.set("descr", alt)
    return (crop_left, crop_right, crop_top, crop_bottom)


def new_slide(prs: Presentation, theme: dict[str, Any]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(theme["colors"]["background"])
    return slide


def add_header(slide, theme: dict[str, Any], geometry: Geometry) -> None:
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    add_rect(slide, geometry.margin_x, 0.4, 0.6, 0.06, rgb(colors["accent"]))
    add_text(
        slide,
        geometry.margin_x,
        0.55,
        geometry.content_w,
        0.70,
        CONTENT["title"],
        font_name=fonts["heading"],
        size=float(sizes["title"]),
        color=rgb(colors["text"]),
        bold=True,
        anchor=MSO_ANCHOR.BOTTOM,
        line_spacing=1.05,
    )
    add_text(
        slide,
        geometry.margin_x,
        1.32,
        geometry.content_w,
        0.36,
        CONTENT["claim"],
        font_name=fonts["body"],
        size=float(sizes["subtitle"]),
        color=rgb(colors["muted"]),
    )


def add_page_footer(slide, theme: dict[str, Any], geometry: Geometry, index: int, total: int) -> None:
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    add_text(
        slide,
        geometry.margin_x,
        geometry.footer_y,
        geometry.content_w * 0.78,
        0.3,
        CONTENT["deck_label"],
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=rgb(colors["muted"]),
    )
    add_text(
        slide,
        geometry.margin_x + geometry.content_w * 0.78,
        geometry.footer_y,
        geometry.content_w * 0.22,
        0.3,
        f"{index} / {total}",
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=rgb(colors["muted"]),
        align=PP_ALIGN.RIGHT,
    )


def add_visual_footer(slide, theme: dict[str, Any], geometry: Geometry, footer: str, top: float) -> None:
    if not footer.strip():
        return
    add_text(
        slide,
        geometry.margin_x,
        top,
        geometry.content_w,
        0.42,
        footer,
        font_name=theme["fonts"]["body"],
        size=float(theme["sizes"]["small"]),
        color=rgb(theme["colors"]["muted"]),
        align=PP_ALIGN.CENTER,
    )


def add_marker(slide, theme: dict[str, Any], center_x: float, center_y: float, label: str, diameter: float = 0.34):
    left = center_x - diameter / 2
    top = center_y - diameter / 2
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left), Inches(top), Inches(diameter), Inches(diameter))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(theme["colors"]["accent"])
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
    set_font(
        run,
        theme["fonts"]["body"],
        float(theme["sizes"]["small"]),
        rgb(theme["colors"]["on_accent"]),
        bold=True,
    )
    return shape


def make_grid_crops() -> tuple[Path, Path]:
    """从现有 design-flow.png 裁出两行卡片条，供 image_grid 使用。"""
    with Image.open(SOURCE_IMAGE) as image:
        image = image.convert("RGB")
        # 原图 1200x1100，标题与第一行卡片在 y=66..580，第二行卡片在 y=650..980。
        first = image.crop((50, 66, 1150, 585))
        second = image.crop((50, 581, 1150, 1100))
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    first_path = BUILD_DIR / "grid-steps-01-02.png"
    second_path = BUILD_DIR / "grid-steps-03-04.png"
    first.save(first_path)
    second.save(second_path)
    return first_path, second_path


def contrast_ratio(l1: float, l2: float) -> float:
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def relative_luminance(color: RGBColor) -> float:
    def channel(value: int) -> float:
        srgb = value / 255.0
        return srgb / 12.92 if srgb <= 0.04045 else ((srgb + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(color[0]) + 0.7152 * channel(color[1]) + 0.0722 * channel(color[2])


def composite_over(base: RGBColor, overlay: RGBColor, opacity: float) -> RGBColor:
    return RGBColor(
        *[int(round(base[i] * (1.0 - opacity) + overlay[i] * opacity)) for i in range(3)]
    )


def build_image_full(
    prs: Presentation,
    theme: dict[str, Any],
    geometry: Geometry,
    *,
    scrim_opacity: float = 0.55,
) -> dict[str, Any]:
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    on_scrim = rgb(colors.get("on_scrim", DEFAULT_ON_SCRIM))
    scrim = rgb(colors.get("scrim", DEFAULT_SCRIM))
    slide = new_slide(prs, theme)
    crops = add_picture_cover(
        slide,
        SOURCE_IMAGE,
        (0.0, 0.0, geometry.slide_w, geometry.slide_h),
        focus="center",
        alt=CONTENT["alt"],
    )
    add_rect(slide, 0.0, 0.0, geometry.slide_w, geometry.slide_h, scrim, opacity=scrim_opacity)
    add_rect(slide, geometry.margin_x, 4.12, 0.6, 0.06, rgb(colors["accent"]))
    add_text(
        slide,
        geometry.margin_x,
        4.30,
        11.0,
        0.66,
        CONTENT["title"],
        font_name=fonts["heading"],
        size=float(sizes["title"]),
        color=on_scrim,
        bold=True,
        line_spacing=1.05,
    )
    add_text(
        slide,
        geometry.margin_x,
        5.06,
        11.0,
        0.80,
        CONTENT["claim"],
        font_name=fonts["body"],
        size=float(sizes["statement"]),
        color=on_scrim,
        line_spacing=1.15,
    )
    footer = visual_footer_text(CONTENT["caption"], CONTENT["source"])
    add_text(
        slide,
        geometry.margin_x,
        6.62,
        geometry.content_w,
        0.30,
        footer,
        font_name=fonts["body"],
        size=float(sizes["small"]),
        color=on_scrim,
    )
    # 记录浅色图片合成后的对比度，供报告评估 scrim 默认值。
    composite = composite_over(RGBColor(255, 255, 255), scrim, scrim_opacity)
    ratio = contrast_ratio(relative_luminance(composite), relative_luminance(on_scrim))
    return {"scrim": scrim_opacity, "white_image_contrast": round(ratio, 2), "crop_lrtb": crops}


def build_image_grid(prs: Presentation, theme: dict[str, Any], geometry: Geometry, crops: tuple[Path, Path]) -> dict[str, Any]:
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    slide = new_slide(prs, theme)
    add_header(slide, theme, geometry)
    footer = visual_footer_text("", CONTENT["source"])
    available_h = geometry.content_h - visual_footer_height(footer)
    columns = 2
    cell_w = (geometry.content_w - geometry.gap * (columns - 1)) / columns
    items = [
        {"path": crops[0], "caption": "步骤 01-02：确认输入，生成方向", "alt": "设计阶段前两步卡片：确认输入与生成方向"},
        {"path": crops[1], "caption": "步骤 03-04：写回主题，确认设计", "alt": "设计阶段后两步卡片：写回主题与确认设计"},
    ]
    with Image.open(items[0]["path"]) as image:
        source_aspect = image.size[0] / image.size[1]
    image_h = cell_w / source_aspect
    caption_h = 0.42
    caption_gap = 0.14
    block_h = image_h + caption_gap + caption_h
    grid_top = geometry.content_top + max((available_h - block_h) / 2, 0.0)
    crop_metrics = []
    for i, item in enumerate(items):
        left = geometry.margin_x + i * (cell_w + geometry.gap)
        crops_frac = add_picture_cover(
            slide,
            item["path"],
            (left, grid_top, cell_w, image_h),
            focus="center",
            alt=item["alt"],
        )
        add_text(
            slide,
            left,
            grid_top + image_h + caption_gap,
            cell_w,
            caption_h,
            item["caption"],
            font_name=fonts["body"],
            size=float(sizes["small"]),
            color=rgb(colors["muted"]),
        )
        crop_metrics.append(crops_frac)
    add_visual_footer(slide, theme, geometry, footer, geometry.content_top + available_h + 0.16)
    add_page_footer(slide, theme, geometry, 2, 3)
    return {"cell": (round(cell_w, 3), round(image_h, 3)), "grid_top": round(grid_top, 3), "crops_lrtb": crop_metrics}


def build_image_annotate(prs: Presentation, theme: dict[str, Any], geometry: Geometry) -> dict[str, Any]:
    colors = theme["colors"]
    fonts = theme["fonts"]
    sizes = theme["sizes"]
    slide = new_slide(prs, theme)
    add_header(slide, theme, geometry)
    footer = visual_footer_text(CONTENT["caption"], CONTENT["source"])
    available_h = geometry.content_h - visual_footer_height(footer)
    split = split_layout(geometry, 62)
    image_box = (split.first_x, geometry.content_top, split.first_w, available_h)
    (draw_l, draw_t, draw_w, draw_h), crops = add_picture_contain(slide, SOURCE_IMAGE, image_box, alt=CONTENT["alt"])
    # 标注点落在原图四张卡片的蓝色编号圆心上，归一化坐标取自 1200x1100 原图。
    annotations = [
        {"x": 133 / 1200, "y": 311 / 1100, "label": "1", "title": "确认输入", "text": "留下输入清单与证据"},
        {"x": 693 / 1200, "y": 311 / 1100, "label": "2", "title": "生成方向", "text": "产出 2 到 3 个变体"},
        {"x": 133 / 1200, "y": 711 / 1100, "label": "3", "title": "写回主题", "text": "固化 DESIGN.md 与 theme token"},
        {"x": 693 / 1200, "y": 711 / 1100, "label": "4", "title": "确认设计", "text": "字段写满后一次确认"},
    ]
    marker_centers = []
    for item in annotations:
        cx = draw_l + item["x"] * draw_w
        cy = draw_t + item["y"] * draw_h
        add_marker(slide, theme, cx, cy, item["label"])
        marker_centers.append((round(cx, 3), round(cy, 3)))
    list_top = geometry.content_top
    item_gap = 0.20
    item_h = (available_h - item_gap * (len(annotations) - 1)) / len(annotations)
    badge_d = 0.30
    for i, item in enumerate(annotations):
        top = list_top + i * (item_h + item_gap)
        add_marker(slide, theme, split.second_x + badge_d / 2, top + 0.15, item["label"], diameter=badge_d)
        add_rich_text(
            slide,
            split.second_x + badge_d + 0.18,
            top - 0.02,
            split.second_w - badge_d - 0.18,
            item_h,
            [(item["title"] + "：", True), (item["text"], False)],
            font_name=fonts["body"],
            size=float(sizes["body"]),
            color=rgb(colors["text"]),
        )
    add_visual_footer(slide, theme, geometry, footer, geometry.content_top + available_h + 0.16)
    add_page_footer(slide, theme, geometry, 3, 3)
    return {
        "image_rect": tuple(round(v, 3) for v in (draw_l, draw_t, draw_w, draw_h)),
        "markers": marker_centers,
        "list_x": round(split.second_x, 3),
        "list_w": round(split.second_w, 3),
    }


def main() -> int:
    if not SOURCE_IMAGE.exists():
        raise SystemExit(f"缺少示例图片：{SOURCE_IMAGE}")
    theme = yaml.safe_load(THEME_PATH.read_text(encoding="utf-8"))
    geometry = geometry_from_theme(theme)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    crops = make_grid_crops()
    prs = Presentation()
    prs.slide_width = Inches(geometry.slide_w)
    prs.slide_height = Inches(geometry.slide_h)
    metrics = {
        "image_full": build_image_full(prs, theme, geometry),
        "image_grid": build_image_grid(prs, theme, geometry, crops),
        "image_annotate": build_image_annotate(prs, theme, geometry),
    }
    pptx_path = BUILD_DIR / "layout-prototypes.pptx"
    prs.save(pptx_path)
    with tempfile.TemporaryDirectory(prefix="ticket23-render-") as tmp:
        pages = render_preview(pptx_path, dpi=100, out_dir=Path(tmp))
        names = ["image_full", "image_grid", "image_annotate"]
        if len(pages) != len(names):
            raise SystemExit(f"渲染页数不符：{len(pages)}")
        for name, page in zip(names, pages):
            shutil.copyfile(page, RENDER_DIR / f"{name}.png")
    # 0.68 scrim 对比变体：验证提高 scrim 后的对比度与观感，不放进主 storyboard。
    variant_prs = Presentation()
    variant_prs.slide_width = Inches(geometry.slide_w)
    variant_prs.slide_height = Inches(geometry.slide_h)
    variant_metrics = build_image_full(variant_prs, theme, geometry, scrim_opacity=0.68)
    variant_path = BUILD_DIR / "image_full_scrim068.pptx"
    variant_prs.save(variant_path)
    with tempfile.TemporaryDirectory(prefix="ticket23-variant-") as tmp:
        pages = render_preview(variant_path, dpi=100, out_dir=Path(tmp))
        shutil.copyfile(pages[0], RENDER_DIR / "image_full_scrim068.png")
    for name, values in metrics.items():
        print(f"{name}: {values}")
    print(f"image_full_scrim068: {variant_metrics}")
    print(f"已生成 {pptx_path}")
    for name in ("image_full", "image_grid", "image_annotate", "image_full_scrim068"):
        print(f"  {RENDER_DIR / (name + '.png')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
