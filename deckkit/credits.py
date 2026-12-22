"""assets/CREDITS.md 的解析、校验与原子写入（离线）。"""

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .model import DeckError

CREDITS_REL = "assets/CREDITS.md"
CREDIT_SCHEMA = 1
CREDIT_KINDS = ("web-search", "ai-generated", "manual", "reuse")
AI_LIMITATIONS = "AI 生成，不得作为事实证据，可能含 artifacts/错误细节"
CREDIT_FIELD_ORDER = (
    "asset",
    "kind",
    "title",
    "creator",
    "source_url",
    "license",
    "license_url",
    "accessed",
    "provider",
    "model",
    "prompt",
    "limitations",
    "details",
    "width",
    "height",
    "sha256",
)
_COMMON_REQUIRED = ("asset", "kind", "title", "creator", "license", "accessed")
_KIND_REQUIRED = {
    "web-search": ("provider", "source_url", "license_url"),
    "ai-generated": ("provider", "model", "prompt", "limitations", "license_url"),
    "manual": (),
    "reuse": (),
}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
AI_LIMITATIONS_REQUIREMENT = (
    "ai-generated 的 limitations 必须至少说明 AI 内容不得作为事实证据，且可能含 artifacts 或错误细节"
)
_AI_LIMITATIONS_MIN_CHARS = 12
_AI_LIMITATIONS_EVIDENCE_KEYWORDS = ("事实证据", "事实依据", "事实", "evidence", "factual", "as fact")
_AI_LIMITATIONS_ARTIFACT_KEYWORDS = ("artifact", "artefact", "错误细节", "瑕疵", "伪影", "失真")
_FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
_TABLE_HEADER = (
    "| Asset | Kind | Title | Creator | License | Source | Accessed |",
    "| --- | --- | --- | --- | --- | --- | --- |",
)


class CreditsError(DeckError):
    """CREDITS.md 结构或条目错误。"""

    code = "invalid-credits"

    def __init__(self, message: str, *, code: str | None = None):
        if code:
            self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class CreditIssue:
    code: str
    message: str
    asset: str | None = None
    field: str | None = None


def credit_path(workspace_root: str | Path) -> Path:
    return Path(workspace_root) / CREDITS_REL


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_asset_rel(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.replace("\\", "/")
    if normalized.startswith("/") or normalized.startswith("./"):
        return False
    parts = normalized.split("/")
    if len(parts) < 2 or parts[0] != "assets":
        return False
    if any(part in ("", ".", "..") for part in parts):
        return False
    return True


def valid_date(value: Any) -> bool:
    """校验 YYYY-MM-DD 格式且真实存在的日期。"""
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def ai_limitations_problem(value: Any) -> str | None:
    """返回 ai-generated limitations 不满足 #19 契约的原因，通过时返回 None。"""
    if not isinstance(value, str) or not value.strip():
        return AI_LIMITATIONS_REQUIREMENT
    text = value.strip()
    if len(text) < _AI_LIMITATIONS_MIN_CHARS:
        return AI_LIMITATIONS_REQUIREMENT
    folded = text.casefold()
    has_evidence = any(keyword in folded for keyword in _AI_LIMITATIONS_EVIDENCE_KEYWORDS)
    has_artifacts = any(keyword in folded for keyword in _AI_LIMITATIONS_ARTIFACT_KEYWORDS)
    if not has_evidence or not has_artifacts:
        return AI_LIMITATIONS_REQUIREMENT
    return None


def validate_entry(entry: dict[str, Any]) -> list[CreditIssue]:
    """按 #19 契约返回单个条目的全部问题。"""
    if not isinstance(entry, dict):
        return [CreditIssue("invalid-credits", "CREDITS 条目必须是映射")]
    issues: list[CreditIssue] = []
    raw_asset = entry.get("asset")
    asset = raw_asset if isinstance(raw_asset, str) else None

    def add(code: str, message: str, field: str | None = None) -> None:
        issues.append(CreditIssue(code, message, asset=asset, field=field))

    if "asset" not in entry or not _nonempty_str(raw_asset):
        add("missing-credit-field", "缺少必填字段 asset", "asset")
    elif not _valid_asset_rel(raw_asset):
        add("invalid-credits", "asset 必须是 assets/ 下的相对路径", "asset")
    kind = entry.get("kind")
    if "kind" not in entry or not _nonempty_str(kind):
        add("missing-credit-field", "缺少必填字段 kind", "kind")
        kind_value = None
    elif kind not in CREDIT_KINDS:
        add("unknown-credit-kind", f"未知的图片来源类型：{kind}", "kind")
        kind_value = None
    else:
        kind_value = kind
    for field in ("title", "creator", "license"):
        if field not in entry or not _nonempty_str(entry.get(field)):
            add("missing-credit-field", f"缺少必填字段 {field}", field)
    if "accessed" not in entry or not _nonempty_str(entry.get("accessed")):
        add("missing-credit-field", "缺少必填字段 accessed", "accessed")
    elif not valid_date(entry.get("accessed")):
        add("invalid-credit-date", f"accessed 必须是有效的 YYYY-MM-DD 日期：{entry.get('accessed')}", "accessed")
    if kind_value is not None:
        for field in _KIND_REQUIRED[kind_value]:
            if field not in entry or not _nonempty_str(entry.get(field)):
                add("missing-credit-field", f"{kind_value} 类型缺少必填字段 {field}", field)
        if kind_value in ("manual", "reuse"):
            has_source = _nonempty_str(entry.get("source_url"))
            has_details = _nonempty_str(entry.get("details"))
            if not has_source and not has_details:
                add("missing-credit-field", f"{kind_value} 类型需要 source_url 或 details", "source_url")
        if kind_value == "ai-generated" and _nonempty_str(entry.get("limitations")):
            problem = ai_limitations_problem(entry.get("limitations"))
            if problem is not None:
                add("missing-credit-field", problem, "limitations")
    return issues


def parse_credits(text: str) -> dict[str, Any]:
    """解析 CREDITS.md 的 YAML frontmatter。"""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        raise CreditsError("assets/CREDITS.md 缺少 YAML frontmatter")
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise CreditsError(f"assets/CREDITS.md 的 YAML frontmatter 无法解析：{exc}") from exc
    if not isinstance(data, dict):
        raise CreditsError("assets/CREDITS.md 的 frontmatter 必须是映射")
    schema = data.get("credit_schema")
    if isinstance(schema, bool) or schema != CREDIT_SCHEMA:
        raise CreditsError("assets/CREDITS.md 的 credit_schema 必须为 1")
    assets = data.get("assets")
    if not isinstance(assets, list):
        raise CreditsError("assets/CREDITS.md 的 assets 必须是列表")
    for index, entry in enumerate(assets):
        if not isinstance(entry, dict):
            raise CreditsError(f"assets/CREDITS.md 第 {index + 1} 个条目必须是映射")
    return {"credit_schema": CREDIT_SCHEMA, "assets": assets}


def read_credits(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise CreditsError(f"无法读取 assets/CREDITS.md：{exc}") from exc
    return parse_credits(text)


def load_credits(workspace_root: str | Path) -> dict[str, Any]:
    target = credit_path(workspace_root)
    if not target.exists():
        return {"credit_schema": CREDIT_SCHEMA, "assets": []}
    return read_credits(target)


def validate_manifest(manifest: dict[str, Any]) -> list[CreditIssue]:
    if not isinstance(manifest, dict):
        return [CreditIssue("invalid-credits", "CREDITS manifest 必须是映射")]
    schema = manifest.get("credit_schema")
    if isinstance(schema, bool) or schema != CREDIT_SCHEMA:
        return [CreditIssue("invalid-credits", "credit_schema 必须为 1")]
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        return [CreditIssue("invalid-credits", "assets 必须是列表")]
    issues: list[CreditIssue] = []
    seen: set[str] = set()
    for entry in assets:
        if not isinstance(entry, dict):
            issues.append(CreditIssue("invalid-credits", "CREDITS 条目必须是映射"))
            continue
        issues.extend(validate_entry(entry))
        asset = entry.get("asset")
        if isinstance(asset, str) and asset in seen:
            issues.append(CreditIssue("invalid-credits", f"重复的 asset 条目：{asset}", asset=asset, field="asset"))
        if isinstance(asset, str):
            seen.add(asset)
    return issues


def validate_credits_text(text: str) -> list[CreditIssue]:
    try:
        manifest = parse_credits(text)
    except CreditsError as exc:
        return [CreditIssue(getattr(exc, "code", "invalid-credits"), str(exc))]
    return validate_manifest(manifest)


def _ordered_entry(entry: dict[str, Any]) -> dict[str, Any]:
    ordered: dict[str, Any] = {}
    for key in CREDIT_FIELD_ORDER:
        if key in entry:
            ordered[key] = entry[key]
    for key, value in entry.items():
        if key not in ordered:
            ordered[key] = value
    return ordered


def _md_cell(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    return text.replace("|", "\\|")


def _source_cell(entry: dict[str, Any]) -> str:
    for key in ("source_url", "details", "license_url", "provider"):
        value = entry.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def render_credits(manifest: dict[str, Any]) -> str:
    assets = sorted(
        (entry for entry in manifest.get("assets", []) if isinstance(entry, dict)),
        key=lambda item: str(item.get("asset", "")),
    )
    data = {"credit_schema": CREDIT_SCHEMA, "assets": assets}
    frontmatter = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).strip("\n")
    lines = ["---", frontmatter, "---", "", "# Asset Credits", "", _TABLE_HEADER[0], _TABLE_HEADER[1]]
    for entry in assets:
        row = (
            entry.get("asset"),
            entry.get("kind"),
            entry.get("title"),
            entry.get("creator"),
            entry.get("license"),
            _source_cell(entry),
            entry.get("accessed"),
        )
        lines.append("| " + " | ".join(_md_cell(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def write_credits(path: str | Path, manifest: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = render_credits(manifest)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_path, target)
    except OSError as exc:
        raise CreditsError(f"无法写入 {CREDITS_REL}：{exc}") from exc
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass


def upsert_credit(workspace_root: str | Path, entry: dict[str, Any]) -> dict[str, Any]:
    """新增或按 asset 替换条目，写回排序后的 CREDITS.md 并返回写入条目。"""
    issues = validate_entry(entry)
    if issues:
        raise CreditsError(issues[0].message, code=issues[0].code)
    manifest = load_credits(workspace_root)
    new_entry = _ordered_entry(entry)
    output: list[dict[str, Any]] = []
    replaced = False
    for item in manifest.get("assets", []):
        if item.get("asset") == new_entry["asset"]:
            if not replaced:
                output.append(new_entry)
                replaced = True
            continue
        output.append(item)
    if not replaced:
        output.append(new_entry)
    output.sort(key=lambda item: str(item.get("asset", "")))
    merged = {"credit_schema": CREDIT_SCHEMA, "assets": output}
    write_credits(credit_path(workspace_root), merged)
    return new_entry
