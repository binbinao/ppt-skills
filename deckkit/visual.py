"""visual v1 主题、角色与 manifest 的确定性规则。"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml

from .layout import Geometry, estimate_paragraph_height

VISUAL_STYLES = (
    "photo",
    "illustration",
    "screenshot",
    "diagram",
    "map",
    "render-3d",
    "texture",
)
CONTAIN_ONLY_STYLES = frozenset({"screenshot", "diagram", "map"})
FOCUS_VALUES = ("center", "top", "bottom", "left", "right")
WEIGHTS = ("quiet", "standard", "dominant")
DENSITIES = ("compact", "standard", "spacious")
FOCAL_SIDES = ("left", "right", "center")
SPLIT_BIASES = ("focal", "balanced", "supporting")
SURFACES = ("plain", "panel")
FLOWS = ("horizontal", "vertical")
BEATS = ("quiet", "steady", "peak")
OVERLAY_MODES = ("none", "scrim")

DENSITY_FACTORS = {"compact": 0.75, "standard": 1.0, "spacious": 1.25}
SPLIT_WIDTHS = {"focal": 65, "balanced": 50, "supporting": 35}
IMAGE_TEXT_WIDTHS = {"focal": 55, "balanced": 45, "supporting": 35}

IMAGE_ROLE_FIELDS = {"fit", "styles", "frame", "overlay"}
COMPOSITION_ROLE_FIELDS = {
    "weight",
    "density",
    "focal_side",
    "split_bias",
    "surface",
    "flow",
}
RHYTHM_ROLE_FIELDS = {"beat"}

DEFAULT_RHYTHM_RULES: dict[str, float | int] = {
    "min_image_page_ratio": 0.25,
    "max_image_page_ratio": 0.60,
    "max_consecutive_image_pages": 2,
    "max_consecutive_peak_pages": 1,
    "max_consecutive_text_pages": 2,
    "max_low_density_ratio": 0.15,
}
RATIO_RULE_KEYS = frozenset(
    {"min_image_page_ratio", "max_image_page_ratio", "max_low_density_ratio"}
)
COUNT_RULE_KEYS = frozenset(
    {"max_consecutive_image_pages", "max_consecutive_peak_pages", "max_consecutive_text_pages"}
)

CLAIM_SLOT_TYPES = frozenset(
    {
        "bullets",
        "big_number",
        "image",
        "image_text",
        "image_grid",
        "image_annotate",
        "two_column",
        "table",
        "cards",
        "process",
        "metrics",
        "chart",
    }
)
IMAGE_SLIDE_TYPES = frozenset(
    {"image", "image_text", "image_full", "image_grid", "image_annotate"}
)
VISUAL_DATA_TYPES = frozenset(
    {"image", "image_text", "image_grid", "image_annotate", "chart", "table", "metrics"}
)
DENSE_CONTENT_TYPES = frozenset({"bullets", "two_column", "cards", "process"})
TEXT_PAGE_TYPES = frozenset({"bullets", "two_column"})
LOW_DENSITY_TYPES = frozenset({"statement", "quote", "big_number"})
RHYTHM_EXCLUDED_TYPES = frozenset({"title", "section", "closing"})

SLIDE_FIELDS_FORBIDDEN_IN_V1 = frozenset(
    {
        "ratio",
        "variant",
        "columns",
        "direction",
        "image_side",
        "image_ratio",
        "fit",
        "focus",
        "scrim",
        "align",
        "frame",
        "overlay",
        "image_fit",
        "image_focus",
        "image_scrim",
        "image_align",
        "style",
        "styles",
    }
)

MANIFEST_REL = "assets/manifest.yaml"
SOURCE_FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("CREDITS.md", re.compile(r"CREDITS\.md", re.I)),
    ("assets/ 路径段", re.compile(r"assets[\\/]", re.I)),
    ("上级相对路径", re.compile(r"\.\.[\\/]")),
    ("file://", re.compile(r"file://", re.I)),
    ("Windows 盘符", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")),
    ("绝对路径", re.compile(r"(?:^|(?<=\s))/(?=[^\s/])", re.M)),
)


@dataclass(frozen=True)
class VisualProblem:
    severity: str
    code: str
    message: str
    path: str | None = None


def is_visual_v1(theme: dict[str, Any]) -> bool:
    return "visual" in theme


def claim_slot_height(subtitle_pt: float, lines: int = 2, line_factor: float = 1.15) -> float:
    return lines * subtitle_pt * line_factor / 72.0


def _role_map(theme: dict[str, Any], key: str) -> dict[str, Any]:
    visual = theme.get("visual")
    if not isinstance(visual, dict):
        return {}
    roles = visual.get(key)
    return roles if isinstance(roles, dict) else {}


def get_image_role(theme: dict[str, Any], name: Any) -> dict[str, Any] | None:
    if not isinstance(name, str) or not name.strip():
        return None
    role = _role_map(theme, "image_roles").get(name.strip())
    return role if isinstance(role, dict) else None


def get_composition_role(theme: dict[str, Any], name: Any) -> dict[str, Any] | None:
    if not isinstance(name, str) or not name.strip():
        return None
    role = _role_map(theme, "composition_roles").get(name.strip())
    return role if isinstance(role, dict) else None


def get_rhythm_role(theme: dict[str, Any], name: Any) -> dict[str, Any] | None:
    if not isinstance(name, str) or not name.strip():
        return None
    role = _role_map(theme, "rhythm_roles").get(name.strip())
    return role if isinstance(role, dict) else None


def density_factor(composition_role: dict[str, Any] | None) -> float:
    if not composition_role:
        return 1.0
    density = composition_role.get("density")
    return DENSITY_FACTORS.get(str(density), 1.0)


def slide_geometry(
    base: Geometry,
    slide_type: str,
    composition_role: dict[str, Any] | None,
    sizes: dict[str, Any],
) -> Geometry:
    factor = density_factor(composition_role)
    claim_h = 0.0
    if slide_type in CLAIM_SLOT_TYPES:
        try:
            claim_h = claim_slot_height(float(sizes.get("subtitle", 18)))
        except (TypeError, ValueError):
            claim_h = claim_slot_height(18.0)
    return replace(
        base,
        gap=base.gap * factor,
        card_gap=base.card_gap * factor,
        card_padding=base.card_padding * factor,
        claim_h=claim_h,
    )


def focal_alignment(composition_role: dict[str, Any] | None, default: str = "left") -> str:
    if composition_role and composition_role.get("focal_side") == "center":
        return "center"
    return default


def image_text_ratio(composition_role: dict[str, Any] | None) -> float:
    bias = str((composition_role or {}).get("split_bias", "balanced"))
    return float(IMAGE_TEXT_WIDTHS.get(bias, 45))


def two_column_ratio(
    composition_role: dict[str, Any] | None,
) -> tuple[float | None, str | None]:
    """返回 (左栏比例, 错误信息)。"""
    role = composition_role or {}
    focal = role.get("focal_side", "left")
    bias = role.get("split_bias", "balanced")
    if focal == "center":
        if bias != "balanced":
            return None, "two_column 在 focal_side=center 时必须使用 split_bias=balanced"
        return 50.0, None
    width = float(SPLIT_WIDTHS.get(str(bias), 50))
    return (width if focal == "left" else 100.0 - width), None


def grid_columns_for_density(composition_role: dict[str, Any] | None, count: int) -> int:
    density = str((composition_role or {}).get("density", "standard"))
    if density == "compact":
        return 2 if count == 2 else 3
    if density == "spacious":
        return 2
    return 2 if count <= 4 else 3


def resolved_rhythm_rules(theme: dict[str, Any]) -> dict[str, float | int | None]:
    """返回合并默认值后的规则；非法值按默认值处理，错误由 validate_visual_theme 报告。"""
    out: dict[str, float | int | None] = dict(DEFAULT_RHYTHM_RULES)
    visual = theme.get("visual")
    if not isinstance(visual, dict):
        return out
    raw = visual.get("rhythm_rules")
    if raw is None:
        return out
    if not isinstance(raw, dict):
        return out
    for key in DEFAULT_RHYTHM_RULES:
        if key not in raw:
            continue
        value = raw[key]
        if value is None or value is False:
            out[key] = None
            continue
        if key in RATIO_RULE_KEYS:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or not 0.0 <= float(value) <= 1.0
            ):
                continue
            out[key] = float(value)
        else:
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                continue
            out[key] = value
    return out


def source_problem(source: str) -> str | None:
    text = source.strip()
    if not text:
        return None
    stripped = re.sub(r"https?://[^\s，,;；、]+", " ", text)
    for label, pattern in SOURCE_FORBIDDEN_PATTERNS:
        if pattern.search(stripped):
            return f"source 含有内部路径痕迹（{label}）：{text}"
    return None


def asset_key(raw: str, workspace_root: str | Path) -> str:
    candidate = Path(raw)
    if candidate.is_absolute():
        try:
            candidate = candidate.relative_to(Path(workspace_root))
        except ValueError:
            return raw
    text = candidate.as_posix()
    while text.startswith("./"):
        text = text[2:]
    return text


def validate_visual_theme(theme: dict[str, Any]) -> list[VisualProblem]:
    problems: list[VisualProblem] = []
    if not is_visual_v1(theme):
        return problems

    def err(message: str, code: str = "invalid-visual", path: str = "theme.yaml") -> None:
        problems.append(VisualProblem("error", code, message, path))

    visual = theme.get("visual")
    if not isinstance(visual, dict):
        err(f"theme visual 必须是 mapping，得到 {visual!r}")
        return problems
    known_top = {"version", "image_roles", "composition_roles", "rhythm_roles", "rhythm_rules"}
    for key in visual:
        if key not in known_top:
            err(f"visual 未知字段：{key!r}")
    version = visual.get("version")
    if isinstance(version, bool) or version != 1:
        err(f"visual.version 必须为 1，得到 {version!r}")

    image_roles = visual.get("image_roles")
    if not isinstance(image_roles, dict):
        err("visual.image_roles 必须是 mapping", "invalid-image-role")
        image_roles = {}
    for name, role in image_roles.items():
        where = f"visual.image_roles.{name}"
        if not isinstance(name, str) or not name.strip():
            err("image_role 名称必须是非空字符串", "invalid-image-role")
            continue
        if not isinstance(role, dict):
            err(f"{where} 必须是 mapping", "invalid-image-role")
            continue
        for key in role:
            if key not in IMAGE_ROLE_FIELDS:
                err(f"{where} 未知字段：{key!r}", "invalid-image-role")
        fit = role.get("fit")
        if fit not in {"contain", "cover"}:
            err(f"{where}.fit 必须是 contain 或 cover，得到 {fit!r}", "invalid-image-role")
        styles = role.get("styles")
        if not isinstance(styles, list) or not styles:
            err(f"{where}.styles 必须是非空数组", "invalid-image-role")
            styles = []
        else:
            for style in styles:
                if style not in VISUAL_STYLES:
                    err(
                        f"{where}.styles 含未知风格 {style!r}，允许：{', '.join(VISUAL_STYLES)}",
                        "invalid-image-role",
                    )
        if fit == "cover":
            bad = [style for style in styles if style in CONTAIN_ONLY_STYLES]
            if bad:
                err(
                    f"{where} 使用 fit=cover 时不能声明只能 contain 的风格：{', '.join(map(str, bad))}",
                    "invalid-image-role",
                )
        frame = role.get("frame")
        if frame not in {"none", "border"}:
            err(f"{where}.frame 必须是 none 或 border，得到 {frame!r}", "invalid-image-role")
        overlay = role.get("overlay")
        if not isinstance(overlay, dict):
            err(f"{where}.overlay 必须是 mapping", "invalid-image-role")
        else:
            mode = overlay.get("mode")
            if mode not in OVERLAY_MODES:
                err(f"{where}.overlay.mode 必须是 none 或 scrim，得到 {mode!r}", "invalid-image-role")
            elif mode == "none":
                for key in overlay:
                    if key != "mode":
                        err(f"{where}.overlay.mode=none 时禁止字段 {key!r}", "invalid-image-role")
            else:
                for key in overlay:
                    if key not in {"mode", "opacity"}:
                        err(f"{where}.overlay 未知字段：{key!r}", "invalid-image-role")
                opacity = overlay.get("opacity")
                if (
                    isinstance(opacity, bool)
                    or not isinstance(opacity, (int, float))
                    or not math.isfinite(float(opacity))
                    or not 0.0 <= float(opacity) <= 0.85
                ):
                    err(
                        f"{where}.overlay.opacity 必须是 0 到 0.85 之间的数值，得到 {opacity!r}",
                        "invalid-image-role",
                    )

    composition_roles = visual.get("composition_roles")
    if not isinstance(composition_roles, dict):
        err("visual.composition_roles 必须是 mapping", "invalid-composition-role")
        composition_roles = {}
    allowed_axes = {
        "weight": WEIGHTS,
        "density": DENSITIES,
        "focal_side": FOCAL_SIDES,
        "split_bias": SPLIT_BIASES,
        "surface": SURFACES,
        "flow": FLOWS,
    }
    for name, role in composition_roles.items():
        where = f"visual.composition_roles.{name}"
        if not isinstance(name, str) or not name.strip():
            err("composition_role 名称必须是非空字符串", "invalid-composition-role")
            continue
        if not isinstance(role, dict):
            err(f"{where} 必须是 mapping", "invalid-composition-role")
            continue
        for key in role:
            if key not in COMPOSITION_ROLE_FIELDS:
                err(f"{where} 未知字段：{key!r}", "invalid-composition-role")
        for key, allowed in allowed_axes.items():
            value = role.get(key)
            if value not in allowed:
                err(
                    f"{where}.{key} 必须是 {'、'.join(allowed)} 之一，得到 {value!r}",
                    "invalid-composition-role",
                )

    rhythm_roles = visual.get("rhythm_roles")
    if not isinstance(rhythm_roles, dict):
        err("visual.rhythm_roles 必须是 mapping", "invalid-rhythm-role")
        rhythm_roles = {}
    for name, role in rhythm_roles.items():
        where = f"visual.rhythm_roles.{name}"
        if not isinstance(name, str) or not name.strip():
            err("rhythm_role 名称必须是非空字符串", "invalid-rhythm-role")
            continue
        if not isinstance(role, dict):
            err(f"{where} 必须是 mapping", "invalid-rhythm-role")
            continue
        for key in role:
            if key not in RHYTHM_ROLE_FIELDS:
                err(f"{where} 未知字段：{key!r}", "invalid-rhythm-role")
        if role.get("beat") not in BEATS:
            err(
                f"{where}.beat 必须是 {'、'.join(BEATS)} 之一，得到 {role.get('beat')!r}",
                "invalid-rhythm-role",
            )

    if "rhythm_rules" in visual:
        rules = visual.get("rhythm_rules")
        if not isinstance(rules, dict):
            err("visual.rhythm_rules 必须是 mapping", "invalid-rhythm-rules")
        else:
            for key in rules:
                if key not in DEFAULT_RHYTHM_RULES:
                    err(f"visual.rhythm_rules 未知字段：{key!r}", "invalid-rhythm-rules")
            for key in DEFAULT_RHYTHM_RULES:
                if key not in rules:
                    continue
                value = rules[key]
                if value is None or value is False:
                    continue
                if key in RATIO_RULE_KEYS:
                    if (
                        isinstance(value, bool)
                        or not isinstance(value, (int, float))
                        or not math.isfinite(float(value))
                        or not 0.0 <= float(value) <= 1.0
                    ):
                        err(
                            f"visual.rhythm_rules.{key} 必须是 0 到 1 之间的数值、false 或 null，得到 {value!r}",
                            "invalid-rhythm-rules",
                        )
                else:
                    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                        err(
                            f"visual.rhythm_rules.{key} 必须是正整数、false 或 null，得到 {value!r}",
                            "invalid-rhythm-rules",
                        )
            min_ratio = rules.get("min_image_page_ratio")
            max_ratio = rules.get("max_image_page_ratio")
            if (
                isinstance(min_ratio, (int, float))
                and not isinstance(min_ratio, bool)
                and isinstance(max_ratio, (int, float))
                and not isinstance(max_ratio, bool)
                and min_ratio > max_ratio
            ):
                err(
                    "visual.rhythm_rules.min_image_page_ratio 不能大于 max_image_page_ratio",
                    "invalid-rhythm-rules",
                )

    return problems


def image_role_slide_conflict(role: dict[str, Any], slide_type: str) -> list[str]:
    """返回 image_role 与版式类型冲突的说明。"""
    conflicts: list[str] = []
    fit = role.get("fit")
    frame = role.get("frame")
    overlay = role.get("overlay") if isinstance(role.get("overlay"), dict) else {}
    mode = overlay.get("mode")
    if slide_type in {"image", "image_text"}:
        if mode != "none":
            conflicts.append("image/image_text 的 image_role.overlay.mode 必须为 none")
    elif slide_type == "image_full":
        if fit != "cover":
            conflicts.append("image_full 的 image_role.fit 必须为 cover")
        if frame != "none":
            conflicts.append("image_full 的 image_role.frame 必须为 none")
        if mode != "scrim":
            conflicts.append("image_full 的 image_role.overlay.mode 必须为 scrim")
    elif slide_type == "image_grid":
        if fit != "cover":
            conflicts.append("image_grid 的 image_role.fit 必须为 cover")
        if frame != "border":
            conflicts.append("image_grid 的 image_role.frame 必须为 border")
        if mode != "none":
            conflicts.append("image_grid 的 image_role.overlay.mode 必须为 none")
    elif slide_type == "image_annotate":
        if fit != "contain":
            conflicts.append("image_annotate 的 image_role.fit 必须为 contain")
        if mode != "none":
            conflicts.append("image_annotate 的 image_role.overlay.mode 必须为 none")
    return conflicts


@dataclass(frozen=True)
class ManifestEntry:
    key: str
    style: str
    focus: str


def load_asset_manifest(
    workspace_root: str | Path,
) -> tuple[dict[str, ManifestEntry] | None, list[VisualProblem]]:
    """读取 assets/manifest.yaml；文件不存在返回 (None, [])。"""
    path = Path(workspace_root) / MANIFEST_REL
    problems: list[VisualProblem] = []
    if not path.exists():
        return None, problems
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        problems.append(VisualProblem("error", "invalid-manifest", f"manifest 无法解析：{exc}", MANIFEST_REL))
        return None, problems
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        problems.append(VisualProblem("error", "invalid-manifest", "assets/manifest.yaml 必须是 YAML mapping", MANIFEST_REL))
        return None, problems
    entries: dict[str, ManifestEntry] = {}
    for raw_key, entry in raw.items():
        if not isinstance(raw_key, str) or not raw_key.strip():
            problems.append(VisualProblem("error", "invalid-manifest", "manifest key 必须是非空路径字符串", MANIFEST_REL))
            continue
        key = asset_key(raw_key.strip(), workspace_root)
        if not isinstance(entry, dict):
            problems.append(VisualProblem("error", "invalid-manifest", f"manifest 条目 {key} 必须是 mapping", MANIFEST_REL))
            continue
        for field in entry:
            if field not in {"style", "focus"}:
                problems.append(
                    VisualProblem(
                        "error",
                        "unknown-manifest-field",
                        f"manifest 条目 {key} 含未知字段：{field!r}",
                        MANIFEST_REL,
                    )
                )
        style = entry.get("style")
        if style is None or (isinstance(style, str) and not style.strip()):
            problems.append(
                VisualProblem(
                    "error",
                    "missing-manifest-style",
                    f"manifest 条目 {key} 缺少必填 style",
                    MANIFEST_REL,
                )
            )
            style = ""
        elif not isinstance(style, str) or style not in VISUAL_STYLES:
            problems.append(
                VisualProblem(
                    "error",
                    "invalid-manifest-style",
                    f"manifest 条目 {key} 的 style 非法：{style!r}",
                    MANIFEST_REL,
                )
            )
            style = ""
        focus_raw = entry.get("focus", "center")
        if focus_raw is None:
            focus_raw = "center"
        if not isinstance(focus_raw, str) or focus_raw not in FOCUS_VALUES:
            problems.append(
                VisualProblem(
                    "error",
                    "invalid-manifest-focus",
                    f"manifest 条目 {key} 的 focus 非法：{focus_raw!r}",
                    MANIFEST_REL,
                )
            )
            focus_raw = "center"
        entries[key] = ManifestEntry(key=key, style=str(style), focus=str(focus_raw))
    return entries, problems


def manifest_entry_for(
    workspace_root: str | Path,
    manifest: dict[str, ManifestEntry] | None,
    raw_path: str,
) -> ManifestEntry | None:
    if manifest is None:
        return None
    return manifest.get(asset_key(raw_path, workspace_root))


def manifest_focus(
    workspace_root: str | Path,
    manifest: dict[str, ManifestEntry] | None,
    raw_path: str,
    default: str = "center",
) -> str:
    entry = manifest_entry_for(workspace_root, manifest, raw_path)
    return entry.focus if entry is not None else default


def grid_sources_mode(items: list[Any], slide_source: str) -> tuple[str | None, str | None]:
    """返回 (模式 item|slide, 错误说明)。"""
    if not items:
        return None, "image_grid 必须包含 2 到 6 张图片"
    item_sources = [str(getattr(item, "source", "") or "").strip() for item in items]
    slide_text = slide_source.strip()
    all_items = all(item_sources)
    any_items = any(item_sources)
    if all_items and not slide_text:
        return "item", None
    if not any_items and slide_text:
        return "slide", None
    if all_items and slide_text:
        return None, "image_grid 不能同时提供逐项 source 与 slide 级 source"
    if any_items and not all_items:
        return None, "image_grid 逐项 source 必须全部提供或全部省略"
    return None, "image_grid 必须提供 slide 级 source 或为每一项提供 source"


def grid_item_caption(item: Any, mode: str | None) -> str:
    caption = str(getattr(item, "caption", "") or "").strip()
    source = str(getattr(item, "source", "") or "").strip()
    if mode == "item" and source:
        return f"{caption} · {source}" if caption else source
    return caption


def footer_text_height(footer: str, width: float, font_pt: float, line_factor: float = 1.15) -> float:
    if not footer.strip():
        return 0.0
    return estimate_paragraph_height(footer, width, font_pt, line_factor=line_factor)
