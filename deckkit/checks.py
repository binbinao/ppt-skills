"""确定性 deck 检查：格式、内容占位、溢出、对比度、素材与节奏。"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageOps

from . import fontscan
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
    METRICS_BLOCK_GAP,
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
    card_row_layout,
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_paragraph_height,
    estimate_table_layout,
    fit_metric_value_font,
    full_bleed_layout,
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
from .visual import (
    COUNT_RULE_KEYS,
    DENSE_CONTENT_TYPES,
    FOCUS_VALUES,
    IMAGE_SLIDE_TYPES,
    MANIFEST_REL,
    RATIO_RULE_KEYS,
    RHYTHM_EXCLUDED_TYPES,
    SLIDE_FIELDS_FORBIDDEN_IN_V1,
    VISUAL_DATA_TYPES,
    VISUAL_STYLES,
    ManifestEntry,
    VisualProblem,
    asset_key,
    claim_slot_height,
    density_factor,
    focal_alignment,
    get_composition_role,
    get_image_role,
    get_rhythm_role,
    grid_columns_for_density,
    grid_item_caption,
    grid_sources_mode,
    image_role_slide_conflict,
    image_text_ratio,
    is_visual_v1,
    load_asset_manifest,
    manifest_entry_for,
    manifest_focus,
    resolved_rhythm_rules,
    slide_geometry,
    source_problem,
    two_column_ratio,
    validate_visual_theme,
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


def _check_theme(workspace: Workspace, issues: list[Issue], dark_used: bool = False) -> None:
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
    if dark_used:
        for key in ("section_bg", "on_section"):
            value = colors.get(key)
            rgb = _parse_hex(value)
            if rgb is None:
                issues.append(
                    Issue(
                        "error",
                        "invalid-color",
                        f"dark section 需要 theme colors.{key} 为 #RRGGBB，得到 {value!r}",
                    )
                )
            else:
                parsed[key] = rgb
        if "section_bg" in parsed and "on_section" in parsed:
            ratio = contrast_ratio(parsed["on_section"], parsed["section_bg"])
            if ratio < 4.5:
                issues.append(
                    Issue(
                        "error",
                        "low-contrast",
                        f"colors.on_section 与 colors.section_bg 对比度 {ratio:.2f}:1，低于 4.5:1",
                    )
                )
            if "accent" in parsed:
                ratio = contrast_ratio(parsed["accent"], parsed["section_bg"])
                if ratio < 3.0:
                    issues.append(
                        Issue(
                            "error",
                            "low-contrast",
                            f"colors.accent 与 colors.section_bg 对比度 {ratio:.2f}:1，低于 3:1",
                        )
                    )

    fonts = theme.get("fonts", {})
    for key in ("heading", "body"):
        value = fonts.get(key)
        if not isinstance(value, str) or not value.strip():
            issues.append(
                Issue("error", "invalid-font", f"theme fonts.{key} 必须是非空字符串，得到 {value!r}")
            )
            continue
        if not fontscan.font_available(value.strip()):
            issues.append(
                Issue(
                    "warning",
                    "font-missing",
                    f"本机未检测到字体 fonts.{key}={value!r}，渲染与预览可能被系统替换",
                )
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


def _append_visual_problems(problems: list[VisualProblem], issues: list[Issue]) -> None:
    for problem in problems:
        issues.append(Issue(problem.severity, problem.code, problem.message, problem.path))


def _check_visual_v1(
    workspace: Workspace,
    slides: list[Slide],
    issues: list[Issue],
) -> dict[str, ManifestEntry] | None:
    theme = workspace.theme
    if not is_visual_v1(theme):
        issues.append(
            Issue(
                "warning",
                "legacy-visual",
                "未启用 visual v1：继续使用 legacy 视觉规则，建议在 theme.yaml 添加 visual 配置",
                "theme.yaml",
            )
        )
        return None

    _append_visual_problems(validate_visual_theme(theme), issues)
    manifest, manifest_problems = load_asset_manifest(workspace.root)
    _append_visual_problems(manifest_problems, issues)

    referenced_keys: set[str] = set()
    references: list[tuple[Slide, str, dict[str, Any] | None]] = []

    for slide in slides:
        rel = slide.rel_path
        meta = slide.meta
        slide_type = slide.type
        for key in sorted(SLIDE_FIELDS_FORBIDDEN_IN_V1):
            if key in meta:
                issues.append(
                    Issue(
                        "error",
                        "forbidden-slide-field",
                        f"{slide_type} 在 visual v1 下不得写 slide 级视觉字段 {key!r}，请使用 composition/image role",
                        rel,
                    )
                )
        if slide_type == "image_grid":
            raw_images = meta.get("images")
            if isinstance(raw_images, list):
                for index, item in enumerate(raw_images, start=1):
                    if isinstance(item, dict):
                        for key in sorted(SLIDE_FIELDS_FORBIDDEN_IN_V1):
                            if key in item:
                                issues.append(
                                    Issue(
                                        "error",
                                        "forbidden-slide-field",
                                        f"image_grid 第 {index} 张图片不得写视觉字段 {key!r}",
                                        rel,
                                    )
                                )

        comp_name = meta.get("composition_role")
        comp = get_composition_role(theme, comp_name)
        if not isinstance(comp_name, str) or not comp_name.strip():
            issues.append(
                Issue("error", "missing-role", f"{slide_type} 缺少 composition_role", rel)
            )
        elif comp is None:
            issues.append(
                Issue(
                    "error",
                    "unknown-role",
                    f"{slide_type} 引用了未知 composition_role：{comp_name!r}",
                    rel,
                )
            )

        rhythm_name = meta.get("rhythm_role")
        rhythm = get_rhythm_role(theme, rhythm_name)
        if not isinstance(rhythm_name, str) or not rhythm_name.strip():
            issues.append(Issue("error", "missing-role", f"{slide_type} 缺少 rhythm_role", rel))
        elif rhythm is None:
            issues.append(
                Issue(
                    "error",
                    "unknown-role",
                    f"{slide_type} 引用了未知 rhythm_role：{rhythm_name!r}",
                    rel,
                )
            )

        image_role: dict[str, Any] | None = None
        if slide_type in IMAGE_SLIDE_TYPES:
            role_name = meta.get("image_role")
            image_role = get_image_role(theme, role_name)
            if not isinstance(role_name, str) or not role_name.strip():
                issues.append(
                    Issue("error", "missing-role", f"{slide_type} 缺少 image_role", rel)
                )
            elif image_role is None:
                issues.append(
                    Issue(
                        "error",
                        "unknown-role",
                        f"{slide_type} 引用了未知 image_role：{role_name!r}",
                        rel,
                    )
                )
            else:
                for conflict in image_role_slide_conflict(image_role, slide_type):
                    issues.append(
                        Issue("error", "image-role-conflict", conflict, rel)
                    )

        if comp is not None:
            weight = comp.get("weight")
            if slide_type == "image_full" and weight != "dominant":
                issues.append(
                    Issue(
                        "error",
                        "composition-weight-conflict",
                        "image_full 的 composition_role.weight 必须为 dominant",
                        rel,
                    )
                )
            if slide_type == "section" and weight != "quiet":
                issues.append(
                    Issue(
                        "error",
                        "composition-weight-conflict",
                        "section 的 composition_role.weight 必须为 quiet",
                        rel,
                    )
                )
            if weight == "quiet" and slide_type in VISUAL_DATA_TYPES:
                issues.append(
                    Issue(
                        "warning",
                        "weight-mismatch",
                        f"quiet 构图不建议用于强视觉/数据页 {slide_type}",
                        rel,
                    )
                )
            if weight == "dominant" and slide_type in DENSE_CONTENT_TYPES:
                issues.append(
                    Issue(
                        "warning",
                        "weight-mismatch",
                        f"dominant 构图不建议用于密集文字/组件页 {slide_type}",
                        rel,
                    )
                )

        if rhythm is not None:
            beat = rhythm.get("beat")
            if slide_type == "image_full" and beat != "peak":
                issues.append(
                    Issue(
                        "error",
                        "rhythm-conflict",
                        "image_full 的 rhythm_role.beat 必须为 peak",
                        rel,
                    )
                )
            if slide_type == "section" and beat != "quiet":
                issues.append(
                    Issue(
                        "error",
                        "rhythm-conflict",
                        "section 的 rhythm_role.beat 必须为 quiet",
                        rel,
                    )
                )
            if comp is not None:
                weight = comp.get("weight")
                if (weight == "dominant" and beat == "quiet") or (
                    weight == "quiet" and beat == "peak"
                ):
                    issues.append(
                        Issue(
                            "warning",
                            "rhythm-weight-conflict",
                            f"rhythm_role.beat={beat} 与 composition_role.weight={weight} 明显矛盾",
                            rel,
                        )
                    )

        if comp is not None:
            focal = comp.get("focal_side")
            bias = comp.get("split_bias")
            if slide_type == "image_text" and focal == "center":
                issues.append(
                    Issue(
                        "error",
                        "invalid-composition-role",
                        "image_text 的 composition_role.focal_side 只接受 left 或 right",
                        rel,
                    )
                )
            if slide_type == "two_column" and focal == "center" and bias != "balanced":
                issues.append(
                    Issue(
                        "error",
                        "invalid-composition-role",
                        "two_column 在 focal_side=center 时必须使用 split_bias=balanced",
                        rel,
                    )
                )

        def add_reference(raw_path: Any, role: dict[str, Any] | None = image_role) -> None:
            if isinstance(raw_path, str) and raw_path.strip():
                references.append((slide, raw_path.strip(), role))

        if slide_type in {"image", "image_text", "image_full", "image_annotate"}:
            for field in ("alt", "caption", "source"):
                value = meta.get(field)
                if not isinstance(value, str) or not value.strip():
                    code = f"missing-{field}"
                    issues.append(
                        Issue("error", code, f"{slide_type} 需要非空 {field}", rel)
                    )
            source_text = str(meta.get("source", "") or "")
            problem = source_problem(source_text)
            if source_text.strip() and problem:
                issues.append(Issue("error", "invalid-source", problem, rel))
            add_reference(meta.get("image"))
        elif slide_type == "image_grid":
            try:
                items = image_grid_items(slide, legacy_visual=False)
            except ValueError as exc:
                items = []
                # parse-error 已经由加载阶段报告；这里保留空列表避免级联崩溃。
            mode, mode_error = grid_sources_mode(items, str(meta.get("source", "") or ""))
            if mode_error:
                issues.append(Issue("error", "grid-source-mismatch", mode_error, rel))
            slide_source = str(meta.get("source", "") or "")
            if slide_source.strip():
                problem = source_problem(slide_source)
                if problem:
                    issues.append(Issue("error", "invalid-source", problem, rel))
            for index, item in enumerate(items, start=1):
                if not item.alt.strip():
                    issues.append(
                        Issue(
                            "error",
                            "missing-alt",
                            f"image_grid 第 {index} 张图片需要非空 alt",
                            rel,
                        )
                    )
                if not item.caption.strip():
                    issues.append(
                        Issue(
                            "error",
                            "missing-caption",
                            f"image_grid 第 {index} 张图片需要非空 caption",
                            rel,
                        )
                    )
                if item.source.strip():
                    problem = source_problem(item.source)
                    if problem:
                        issues.append(Issue("error", "invalid-source", problem, rel))
                add_reference(item.path)
            if items:
                columns = grid_columns_for_density(comp, len(items))
                density = str((comp or {}).get("density", "standard"))
                spacious_rows = density == "spacious" and len(items) in {5, 6}
                if len(items) % columns != 0 and not spacious_rows:
                    issues.append(
                        Issue(
                            "warning",
                            "grid-incomplete-row",
                            f"image_grid {len(items)} 张图按 {columns} 列排布，末行不完整",
                            rel,
                        )
                    )

    if references:
        if manifest is None:
            if not manifest_problems:
                issues.append(
                    Issue(
                        "error",
                        "missing-manifest",
                        f"visual v1 引用图片时需要 {MANIFEST_REL}",
                        MANIFEST_REL,
                    )
                )
        else:
            for slide, raw_path, role in references:
                key = asset_key(raw_path, workspace.root)
                referenced_keys.add(key)
                entry = manifest_entry_for(workspace.root, manifest, raw_path)
                if entry is None:
                    issues.append(
                        Issue(
                            "error",
                            "missing-manifest-entry",
                            f"{MANIFEST_REL} 缺少被引用图片的条目：{key}",
                            slide.rel_path,
                        )
                    )
                elif entry.style and role is not None:
                    styles = role.get("styles")
                    if isinstance(styles, list) and styles and entry.style not in styles:
                        issues.append(
                            Issue(
                                "error",
                                "style-not-allowed",
                                f"{key} 的 manifest style={entry.style!r} 不在当前 image_role.styles 中",
                                slide.rel_path,
                            )
                        )
    if manifest is not None:
        for key in manifest:
            if key not in referenced_keys:
                issues.append(
                    Issue(
                        "error",
                        "unknown-manifest-key",
                        f"{MANIFEST_REL} 含未被任何 slide 引用的 key：{key}",
                        MANIFEST_REL,
                    )
                )

    rules = resolved_rhythm_rules(theme)
    content = [slide for slide in slides if slide.type not in RHYTHM_EXCLUDED_TYPES]
    image_pages = [slide for slide in content if slide.type in IMAGE_SLIDE_TYPES]
    if content:
        ratio = len(image_pages) / len(content)
        min_ratio = rules.get("min_image_page_ratio")
        max_ratio = rules.get("max_image_page_ratio")
        if isinstance(min_ratio, (int, float)) and ratio < float(min_ratio) - 1e-9:
            issues.append(
                Issue(
                    "warning",
                    "image-page-ratio",
                    f"图片页占比 {ratio:.2f} 低于下限 {float(min_ratio):.2f}",
                )
            )
        if isinstance(max_ratio, (int, float)) and ratio > float(max_ratio) + 1e-9:
            issues.append(
                Issue(
                    "warning",
                    "image-page-ratio",
                    f"图片页占比 {ratio:.2f} 高于上限 {float(max_ratio):.2f}",
                )
            )

    def scan_consecutive(
        limit_value: Any,
        code: str,
        label: str,
        predicate: Callable[[Slide], bool],
    ) -> None:
        if not isinstance(limit_value, int) or isinstance(limit_value, bool) or limit_value <= 0:
            return
        run: list[Slide] = []

        def flush() -> None:
            if len(run) > limit_value:
                issues.append(
                    Issue(
                        "warning",
                        code,
                        f"连续 {len(run)} 页{label}，超过上限 {limit_value} 页",
                        run[0].rel_path,
                    )
                )
            run.clear()

        for item in slides:
            if predicate(item):
                run.append(item)
            else:
                flush()
        flush()

    scan_consecutive(
        rules.get("max_consecutive_image_pages"),
        "consecutive-image-pages",
        "图片页",
        lambda item: item.type in IMAGE_SLIDE_TYPES,
    )
    scan_consecutive(
        rules.get("max_consecutive_peak_pages"),
        "consecutive-peak-pages",
        " peak 页",
        lambda item: item.type not in RHYTHM_EXCLUDED_TYPES
        and (get_rhythm_role(theme, item.value("rhythm_role")) or {}).get("beat") == "peak",
    )
    scan_consecutive(
        rules.get("max_consecutive_text_pages"),
        "consecutive-text-pages",
        "纯文字内容页",
        lambda item: item.type in {"bullets", "two_column"},
    )

    max_low = rules.get("max_low_density_ratio")
    if isinstance(max_low, (int, float)) and content:
        low_density = [item for item in content if item.type in LOW_DENSITY_TYPES]
        limit = math.ceil(len(content) * float(max_low) - 1e-12)
        if len(low_density) > limit:
            issues.append(
                Issue(
                    "warning",
                    "low-density-ratio",
                    f"低密度页面 {len(low_density)} 页，超过上限 {limit} 页（内容页 {len(content)}，阈值 {float(max_low):g}）",
                )
            )

    return manifest


def _check_slide(
    slide: Slide,
    workspace: Workspace,
    geometry: Geometry,
    issues: list[Issue],
    credits: dict[str, dict[str, Any]] | None = None,
    manifest: dict[str, ManifestEntry] | None = None,
) -> None:
    rel = slide.rel_path
    theme = workspace.theme
    sizes = theme.get("sizes", {})
    config = workspace.config
    v1 = is_visual_v1(theme)
    composition = get_composition_role(theme, slide.value("composition_role")) if v1 else None
    rhythm = get_rhythm_role(theme, slide.value("rhythm_role")) if v1 else None
    image_role = get_image_role(theme, slide.value("image_role")) if v1 else None
    if v1:
        geometry = slide_geometry(geometry, slide.type, composition, sizes)

    def check_claim_slot(
        text: str,
        width: float,
        font_pt: float,
        height: float,
        line_factor: float = 1.15,
    ) -> None:
        if not text.strip():
            return
        lines = estimate_lines(text, width, font_pt)
        estimated = estimate_paragraph_height(text, width, font_pt, line_factor=line_factor)
        if lines > 2 or estimated > height + 0.05:
            issues.append(
                Issue(
                    "error",
                    "claim-overflow",
                    f"claim 估算 {lines} 行 / {estimated:.2f}in，超过 claim 槽 {height:.2f}in（最多 2 行）",
                    rel,
                )
            )

    def footer_reservation(footer: str, width: float) -> float:
        if v1:
            return visual_footer_height(footer, width=width, font_pt=float(sizes["small"]), line_factor=1.15)
        return visual_footer_height(footer)

    def check_footer(
        label: str,
        footer: str,
        width: float,
        slot_h: float | None = None,
    ) -> None:
        if not footer.strip():
            return
        small = float(sizes["small"])
        if v1:
            slot = slot_h
            if slot is None:
                slot = max(0.1, geometry.content_h - VISUAL_FOOTER_GAP - 0.5)
            check_text(label, footer, width, small, slot, line_factor=1.15)
        else:
            check_text(label, footer, width, small, VISUAL_FOOTER_H if slot_h is None else slot_h, line_factor=1.15)

    def warn_underfilled(fill: float) -> None:
        threshold = config.min_content_fill_ratio
        if threshold is None or fill >= threshold:
            return
        if v1 and ((rhythm or {}).get("beat") == "quiet" or (composition or {}).get("weight") == "quiet"):
            return
        issues.append(
            Issue(
                "warning",
                "underfilled-layout",
                f"{slide.type} 估算内容填充率 {fill * 100:.0f}%，低于 min_content_fill_ratio={threshold:g}（{threshold * 100:.0f}%）：补充证据细节或改用更密集的版式",
                rel,
            )
        )

    def check_source(source: str) -> None:
        if not source.strip():
            issues.append(Issue("warning", "missing-source", f"{slide.type} 建议提供 source 来源", rel))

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
    metric_size = float(sizes.get("metric", sizes["section"]))

    def check_normal_claim(width: float | None = None) -> None:
        if v1 and geometry.claim_h > 0:
            check_claim_slot(
                slide.claim,
                width if width is not None else geometry.content_w,
                subtitle_size,
                geometry.claim_h,
                line_factor=1.15,
            )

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
        check_normal_claim()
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
        check_normal_claim()
        caption = str(slide.value("caption", "") or "")
        source = str(slide.value("source", "") or "")
        check_source(source)
        footer = visual_footer_text(caption, source)
        check_footer("视觉说明", footer, geometry.content_w)
        return

    if slide.type == "image":
        if slide.title:
            check_title(slide.title, geometry.content_w, title_size, geometry.title_h)
        if v1:
            check_normal_claim()
        footer = _image_footer(slide)
        if v1 and image_role is not None:
            fit = str(image_role.get("fit", "contain"))
            focus = manifest_focus(
                workspace.root,
                manifest,
                str(slide.value("image") or ""),
                default="center",
            )
        else:
            fit, focus = image_fit_focus(slide)
        footer_h = footer_reservation(footer, geometry.content_w)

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
        if v1:
            check_footer("图片说明", footer, geometry.content_w)
        else:
            _check_image_alt_caption(slide, "image", issues, rel)
            check_text("图片说明", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    if slide.type == "image_full":
        footer = _image_footer(slide)
        if v1:
            focal_side = str((composition or {}).get("focal_side", "left"))
            if focal_side not in {"left", "right", "center"}:
                focal_side = "left"
            full_claim_h = claim_slot_height(subtitle_size, lines=2, line_factor=1.15)
            layout = full_bleed_layout(
                geometry,
                focal_side=focal_side,
                title=slide.title,
                claim=slide.claim,
                caption=str(slide.value("caption", "") or ""),
                source=str(slide.value("source", "") or ""),
                title_pt=title_size,
                claim_pt=subtitle_size,
                small_pt=small_size,
                claim_h=full_claim_h,
                title_max_lines=2,
                claim_max_lines=2,
            )
            if layout.title is not None:
                check_title(
                    slide.title,
                    layout.title.w,
                    title_size,
                    layout.title.h,
                    line_factor=1.05,
                )
            check_claim_slot(
                slide.claim,
                layout.claim.w,
                subtitle_size,
                layout.claim.h,
                line_factor=1.15,
            )
            if layout.footer is not None:
                check_footer(
                    "图片说明",
                    layout.footer_text,
                    layout.footer.w,
                    slot_h=layout.footer.h,
                )
            if layout.bottom > layout.safe.bottom + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"image_full 文字块底部 {layout.bottom:.2f}in 超出安全区底边 {layout.safe.bottom:.2f}in",
                        rel,
                    )
                )
            focus = manifest_focus(
                workspace.root,
                manifest,
                str(slide.value("image") or ""),
                default="center",
            )
        else:
            if slide.title:
                check_title(slide.title, geometry.content_w, title_size, FULL_TITLE_H, line_factor=1.05)
            check_text("claim", slide.claim, geometry.content_w, statement_size, FULL_CLAIM_H, line_factor=1.2)
            focus = image_fit_focus(slide, default_fit="cover")[1]

        def full_width(pixel_w: int, pixel_h: int) -> float:
            return image_placement(
                0.0,
                0.0,
                geometry.slide_w,
                geometry.slide_h,
                pixel_w,
                pixel_h,
                fit="cover",
                focus=focus,
            ).width

        _check_image_reference(
            slide.value("image"), slide, workspace, issues, credits, full_width
        )
        if v1:
            overlay = (image_role or {}).get("overlay")
            raw_opacity = overlay.get("opacity", 0.0) if isinstance(overlay, dict) else 0.0
            try:
                opacity = float(raw_opacity)
            except (TypeError, ValueError):
                opacity = 0.0
            if not math.isfinite(opacity):
                opacity = 0.0
            _check_image_contrast(
                slide,
                workspace,
                geometry,
                layout,
                opacity=opacity,
                focus=focus,
                issues=issues,
            )
        else:
            _check_image_alt_caption(slide, "image_full", issues, rel)
            check_text("图片说明", footer, geometry.content_w, small_size, VISUAL_FOOTER_H, line_factor=1.15)
        return

    if slide.type == "image_grid":
        if v1:
            check_title(slide.title, geometry.content_w, title_size, geometry.title_h, line_factor=1.0)
            check_claim_slot(
                slide.claim,
                geometry.content_w,
                subtitle_size,
                geometry.claim_h,
                line_factor=1.15,
            )
        else:
            check_title(slide.title, geometry.content_w, title_size, IMAGE_HEADER_TITLE_H, line_factor=1.0)
            check_text("claim", slide.claim, geometry.content_w, subtitle_size, IMAGE_HEADER_CLAIM_H, line_factor=1.15)
        items = image_grid_items(slide, legacy_visual=not v1)
        columns = (
            grid_columns_for_density(composition, len(items))
            if v1
            else image_grid_columns(slide, items)
        )
        source_text = str(slide.value("source", "") or "")
        footer = visual_footer_text("", source_text)
        footer_h = footer_reservation(footer, geometry.content_w)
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
        if layout.row_h < 0.6 or layout.image_h < 0.4:
            issues.append(
                Issue(
                    "error",
                    "grid-overflow",
                    f"image_grid 单元格高度不足（行高 {layout.row_h:.2f}in，图片区 {layout.image_h:.2f}in）",
                    rel,
                )
            )
        if not any(caption_texts) and not v1:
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
            if not v1 and not item.alt:
                issues.append(
                    Issue("warning", "missing-alt", f"image_grid 第 {index} 张图片建议提供 alt 替代文本", rel)
                )
            caption_text = caption_texts[index - 1]
            if caption_text:
                check_text(
                    f"第 {index} 张图片说明",
                    caption_text,
                    layout.cell_w,
                    small_size,
                    GRID_CAPTION_H,
                    line_factor=1.15,
                )
        check_footer("视觉来源", footer, geometry.content_w)
        return

    if slide.type == "image_annotate":
        if v1:
            check_title(slide.title, geometry.content_w, title_size, geometry.title_h, line_factor=1.0)
            check_claim_slot(
                slide.claim,
                geometry.content_w,
                subtitle_size,
                geometry.claim_h,
                line_factor=1.15,
            )
        else:
            check_title(slide.title, geometry.content_w, title_size, IMAGE_HEADER_TITLE_H, line_factor=1.0)
            check_text("claim", slide.claim, geometry.content_w, subtitle_size, IMAGE_HEADER_CLAIM_H, line_factor=1.15)
        footer = _image_footer(slide)
        footer_h = footer_reservation(footer, geometry.content_w)
        layout = annotate_layout(geometry, footer_h)
        if v1 and image_role is not None:
            fit = str(image_role.get("fit", "contain"))
            focus = manifest_focus(
                workspace.root,
                manifest,
                str(slide.value("image") or ""),
                default="center",
            )
        else:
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
        if not v1:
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

        check_footer("视觉说明", footer, geometry.content_w)
        return

    check_title(slide.title, geometry.content_w, title_size, geometry.title_h)
    if v1 and slide.type != "image_text":
        check_normal_claim()

    if slide.type == "image_text":
        if v1:
            focal = str((composition or {}).get("focal_side", "left"))
            side = focal if focal in {"left", "right"} else "left"
            ratio = image_text_ratio(composition)
        else:
            side, ratio = image_text_settings(slide)
        left_ratio = ratio if side == "left" else 100 - ratio
        split = split_layout(geometry, left_ratio)
        if side == "left":
            image_x, image_w = split.first_x, split.first_w
            text_w = split.second_w
        else:
            image_x, image_w = split.second_x, split.second_w
            text_w = split.first_w
        if v1:
            check_normal_claim(text_w)
        footer = _image_footer(slide)
        if footer.strip():
            caption_h = (
                visual_footer_text_height(footer, image_w, small_size, line_factor=1.15)
                if v1
                else VISUAL_FOOTER_H
            )
            caption_gap = VISUAL_FOOTER_GAP
        else:
            caption_h = 0.0
            caption_gap = 0.0
        if v1 and image_role is not None:
            fit = str(image_role.get("fit", "contain"))
            focus = manifest_focus(
                workspace.root,
                manifest,
                str(slide.value("image") or ""),
                default="center",
            )
        else:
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
        if v1:
            check_footer("图片说明", footer, image_w)
        else:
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
        sections = parse_sections(slide.body)
        if v1:
            columns = len(sections)
            if columns < 1:
                issues.append(Issue("error", "empty-card", "cards 至少需要 1 个 ## 卡片", rel))
                columns = 1
            row_layout = str((composition or {}).get("flow", "horizontal")) == "vertical"
        else:
            columns = card_columns(slide)
            row_layout = False
            if len(sections) != columns:
                issues.append(
                    Issue(
                        "error",
                        "card-count-mismatch",
                        f"cards 需要 {columns} 个 ## 卡片，实际 {len(sections)} 个",
                        rel,
                    )
                )
        footer = visual_footer_text(
            str(slide.value("caption", "") or ""),
            str(slide.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_reservation(footer, geometry.content_w) if footer else 0.0
        if row_layout:
            rows = card_row_layout(geometry, max(columns, 1), footer_h=footer_h)
            inner_full_w = max(rows.card_w - 2 * rows.padding_h, 0.5)
            for index, (heading, body) in enumerate(sections):
                heading = heading.strip()
                body = body.strip()
                if not heading or not body:
                    issues.append(Issue("error", "empty-card", f"第 {index + 1} 个卡片需要标题和内容", rel))
                heading_h = 0.0
                if heading:
                    if estimate_lines(heading, rows.heading_w, subtitle_size) > 1:
                        issues.append(
                            Issue(
                                "warning",
                                "card-title-long",
                                f"卡片标题估算超过 1 行：{heading}",
                                rel,
                            )
                        )
                    heading_h = estimate_paragraph_height(
                        heading, rows.heading_w, subtitle_size, line_factor=1.15
                    )
                if not body:
                    continue
                body_w = rows.body_w if heading else inner_full_w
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
                    body_h = estimate_bullets_height(items, body_w, column_size, spacing_pt=4.0)
                else:
                    body_h = estimate_paragraph_height(body, body_w, column_size)
                total = max(heading_h, body_h)
                if total > rows.inner_h + 0.05:
                    issues.append(
                        Issue(
                            "error",
                            "text-overflow",
                            f"卡片「{heading or index + 1}」估算高度 {total:.2f}in，超过内区 {rows.inner_h:.2f}in",
                            rel,
                        )
                    )
            return
        layout = card_grid_layout(geometry, columns, footer_h=footer_h)
        card_heading_gap = CARD_HEADING_GAP * (density_factor(composition) if v1 else 1.0)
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
            gap = card_heading_gap if heading else 0.0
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
        if v1:
            direction = str((composition or {}).get("flow", "horizontal"))
            if direction not in {"horizontal", "vertical"}:
                direction = "horizontal"
        else:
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
        footer = visual_footer_text(
            str(slide.value("caption", "") or ""),
            str(slide.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_reservation(footer, geometry.content_w) if footer else 0.0
        layout = process_layout(geometry, len(steps), direction, footer_h=footer_h)
        process_note_size = max(body_size - 2, config.min_font_pt)
        max_needed = 0.0
        max_line_fill = 0.0
        valid_steps = 0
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
            max_needed = max(max_needed, needed)
            heading_capacity = layout.text_w * 72.0 / subtitle_size if subtitle_size > 0 else 0.0
            note_capacity = layout.text_w * 72.0 / process_note_size if process_note_size > 0 else 0.0
            line_fill = max(
                char_units(heading) / heading_capacity if heading_capacity > 0 else 0.0,
                char_units(note) / note_capacity if note_capacity > 0 else 0.0,
            )
            max_line_fill = max(max_line_fill, min(line_fill, 1.0))
            valid_steps += 1
        if valid_steps:
            if direction == "vertical":
                vertical_fill = (
                    min(max_needed / layout.available_h, 1.0) if layout.available_h > 0 else 0.0
                )
                warn_underfilled(min(vertical_fill, max_line_fill))
            else:
                warn_underfilled(max_line_fill)
        return

    if slide.type == "metrics":
        items = parse_metrics_items(slide.body)
        caption = str(slide.value("caption", "") or "")
        source = str(slide.value("source", "") or "")
        check_source(source)
        footer = visual_footer_text(caption, source)
        check_footer("视觉说明", footer, geometry.content_w)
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
        layout = metrics_layout(
            geometry,
            len(items),
            footer_reservation(footer, geometry.content_w),
            follow_label=v1,
        )
        note_size = metric_note_size(sizes, v1)
        max_content_h = 0.0
        for value, label, note in items:
            label_h = estimate_paragraph_height(label, layout.inner_w, body_size, line_factor=1.15)
            content_h = layout.value_h + METRICS_BLOCK_GAP + label_h
            if note:
                note_h = estimate_paragraph_height(note, layout.inner_w, note_size, line_factor=1.15)
                content_h += METRICS_BLOCK_GAP + note_h
            max_content_h = max(max_content_h, content_h)
        fill = min(max_content_h / layout.block_h, 1.0) if layout.block_h > 0 else 0.0
        warn_underfilled(fill)
        for value, label, note in items:
            _, overflow = fit_metric_value_font(value, layout.inner_w, metric_size, config.min_font_pt)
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
                check_text("指标说明", note, layout.inner_w, note_size, layout.note_h, line_factor=1.15)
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
        if v1:
            ratio, _ratio_error = two_column_ratio(composition)
            if ratio is None:
                ratio = 50.0
            variant = str((composition or {}).get("surface", "plain"))
        else:
            ratio, variant = two_column_settings(slide)
        footer = visual_footer_text(
            str(slide.value("caption", "") or ""),
            str(slide.value("source", "") or ""),
        ) if v1 else ""
        footer_h = footer_reservation(footer, geometry.content_w) if footer else 0.0
        available_content_h = max(geometry.content_h - footer_h, 0.5)
        if ratio == 50.0 and variant == "plain":
            widths = [geometry.column_w, geometry.column_w]
        else:
            split = split_layout(geometry, ratio)
            widths = [split.first_w, split.second_w]
        all_items: list[tuple[int, str]] = []
        max_estimated = 0.0
        fill_available = 0.0
        for index, (heading, body) in enumerate(sections):
            col_w = widths[min(index, len(widths) - 1)]
            if variant == "panel":
                heading_w = max(col_w - 2 * geometry.card_padding, 0.1)
                body_w = heading_w
                available = max(available_content_h - 2 * geometry.card_padding - 0.65, 0.2)
            else:
                heading_w = col_w
                body_w = col_w
                available = available_content_h - 0.65
            check_text(f"分栏标题「{heading}」", heading, heading_w, subtitle_size, 0.55, line_factor=1.15)
            items = parse_bullets(body)
            all_items.extend(items)
            estimated = estimate_bullets_height(items, body_w, column_size)
            max_estimated = max(max_estimated, estimated)
            fill_available = available
            if estimated > available + 0.05:
                issues.append(
                    Issue(
                        "error",
                        "text-overflow",
                        f"分栏「{heading}」要点估算高度 {estimated:.2f}in，超过 {available:.2f}in",
                        rel,
                    )
                )
        if sections:
            fill = max_estimated / fill_available if fill_available > 0 else 0.0
            warn_underfilled(fill)
        check_bullet_count(all_items)
        check_short_bullets(all_items)

    elif slide.type == "table":
        rows = parse_table(slide.body)
        caption = str(slide.value("caption", "") or "")
        source = str(slide.value("source", "") or "")
        check_source(source)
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
        footer = visual_footer_text(caption, source)
        check_footer("视觉说明", footer, geometry.content_w)
        available_h = geometry.content_h - footer_reservation(footer, geometry.content_w)
        table_layout = estimate_table_layout(
            rows,
            geometry.content_w,
            table_font_size(theme),
            available_h,
            content_aware=v1,
        )
        if table_layout.total_height > available_h + 0.05:
            issues.append(
                Issue(
                    "error",
                    "table-overflow",
                    f"表格估算高度 {table_layout.total_height:.2f}in，超过可用内容区 {available_h:.2f}in",
                    rel,
                )
            )


def _check_image_contrast(
    slide: Slide,
    workspace: Workspace,
    geometry: Geometry,
    layout: Any,
    *,
    opacity: float,
    focus: str,
    issues: list[Issue],
) -> None:
    theme = workspace.theme
    colors = theme.get("colors")
    if not isinstance(colors, dict):
        return
    scrim = _parse_hex(colors.get("scrim"))
    on_scrim = _parse_hex(colors.get("on_scrim"))
    if scrim is None or on_scrim is None:
        return
    raw_image = str(slide.value("image") or "").strip()
    if not raw_image:
        return
    image_path = Path(raw_image)
    if not image_path.is_absolute():
        image_path = workspace.root / image_path
    if not image_path.is_file():
        return
    rects = [
        rect
        for rect in (layout.title, layout.claim, layout.footer)
        if rect is not None and rect.w > 0.02 and rect.h > 0.02
    ]
    if not rects:
        safe = getattr(layout, "safe", None)
        if safe is None or safe.w <= 0.02 or safe.h <= 0.02:
            return
        rects = [safe]
    opacity = max(0.0, min(1.0, float(opacity)))
    on_lum = luminance(on_scrim)
    channel_weights = (
        [0.2126 * _linear(int(round(opacity * scrim[0] + (1.0 - opacity) * v))) for v in range(256)],
        [0.7152 * _linear(int(round(opacity * scrim[1] + (1.0 - opacity) * v))) for v in range(256)],
        [0.0722 * _linear(int(round(opacity * scrim[2] + (1.0 - opacity) * v))) for v in range(256)],
    )
    below: float | None = None
    above: float | None = None
    exact = False
    try:
        with Image.open(image_path) as raw:
            if getattr(raw, "n_frames", 1) > 1:
                return
            image = ImageOps.exif_transpose(raw).convert("RGB")
            pixel_w, pixel_h = image.size
            if pixel_w <= 0 or pixel_h <= 0:
                return
            placement = image_placement(
                0.0,
                0.0,
                geometry.slide_w,
                geometry.slide_h,
                pixel_w,
                pixel_h,
                fit="cover",
                focus=focus,
            )
            visible_w = max(1.0 - placement.crop_left - placement.crop_right, 1e-6)
            visible_h = max(1.0 - placement.crop_top - placement.crop_bottom, 1e-6)
            scale_x = visible_w / max(placement.width, 1e-6)
            scale_y = visible_h / max(placement.height, 1e-6)
            sx_offset = placement.crop_left - placement.left * scale_x
            sy_offset = placement.crop_top - placement.top * scale_y
            wr, wg, wb = channel_weights
            for rect in rects:
                x0 = max(0.0, rect.x)
                x1 = min(geometry.slide_w, rect.right)
                y0 = max(0.0, rect.y)
                y1 = min(geometry.slide_h, rect.bottom)
                if x1 <= x0 or y1 <= y0:
                    continue
                sx0 = int(max(0, min(pixel_w - 1, math.floor((sx_offset + x0 * scale_x) * pixel_w))))
                sx1 = int(max(sx0 + 1, min(pixel_w, math.ceil((sx_offset + x1 * scale_x) * pixel_w))))
                sy0 = int(max(0, min(pixel_h - 1, math.floor((sy_offset + y0 * scale_y) * pixel_h))))
                sy1 = int(max(sy0 + 1, min(pixel_h, math.ceil((sy_offset + y1 * scale_y) * pixel_h))))
                data = image.crop((sx0, sy0, sx1, sy1)).tobytes()
                for offset in range(0, len(data), 3):
                    lum = wr[data[offset]] + wg[data[offset + 1]] + wb[data[offset + 2]]
                    if lum < on_lum:
                        if below is None or lum > below:
                            below = lum
                    elif lum > on_lum:
                        if above is None or lum < above:
                            above = lum
                    else:
                        exact = True
    except (OSError, ValueError):
        return
    min_ratio: float | None = 1.0 if exact else None
    for candidate in (below, above):
        if candidate is None:
            continue
        ratio = (
            (max(candidate, on_lum) + 0.05) / (min(candidate, on_lum) + 0.05)
        )
        if min_ratio is None or ratio < min_ratio:
            min_ratio = ratio
    if min_ratio is not None and min_ratio < 4.5 - 1e-9:
        issues.append(
            Issue(
                "error",
                "image-contrast",
                f"image_full 文字与遮罩合成图对比度最低 {min_ratio:.2f}:1，低于 4.5:1（opacity={opacity:g}）",
                slide.rel_path,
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

    try:
        files = iter_slide_files(workspace)
    except DeckError as exc:
        issues.append(Issue("error", "missing-slides", str(exc)))
        return issues
    if not files:
        issues.append(Issue("error", "missing-slides", "slides/ 下没有 .md 文件"))
        return issues

    legacy_visual = not is_visual_v1(workspace.theme)
    slides: list[Slide] = []
    for index, path in enumerate(files):
        try:
            slide = parse_slide(path, index, legacy_visual=legacy_visual)
        except SlideError as exc:
            issues.append(Issue("error", "parse-error", exc.message, f"slides/{path.name}"))
            continue
        slides.append(slide)

    _check_theme(workspace, issues, dark_used=any(slide.dark for slide in slides))
    geometry = geometry_from_theme(workspace.theme)

    visible = [slide for slide in slides if not slide.hidden]
    effective_max = workspace.config.max_slides
    if effective_max is None and workspace.config.duration_min:
        effective_max = math.ceil(float(workspace.config.duration_min) * 2)
    if effective_max is not None and len(visible) > int(effective_max):
        reason = "max_slides" if workspace.config.max_slides is not None else "duration_min * 2"
        hidden_note = ""
        if len(slides) > len(visible):
            hidden_note = f"（另有 {len(slides) - len(visible)} 页 hidden 不计入）"
        issues.append(
            Issue(
                "error",
                "too-many-slides",
                f"有效 {len(visible)} 页，超过上限 {int(effective_max)}（来自 {reason}）{hidden_note}",
            )
        )

    manifest = _check_visual_v1(workspace, slides, issues)
    credits = _check_credits(workspace, issues)
    for slide in slides:
        _check_slide(slide, workspace, geometry, issues, credits, manifest)
    if not is_visual_v1(workspace.theme):
        _check_rhythm(workspace, slides, issues)
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(issue.severity == "error" for issue in issues)


def check_root(root: str | Path = ".") -> tuple[list[Issue], Workspace]:
    workspace = load_workspace(root)
    return check_workspace(workspace), workspace
