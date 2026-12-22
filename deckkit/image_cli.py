"""deckkit image 命令组（搜索、获取、生成与导入图片）。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path
from typing import Any, Callable, Mapping

from . import image_supply as supply
from .credits import (
    AI_LIMITATIONS,
    CREDITS_REL,
    CreditsError,
    load_credits,
    upsert_credit,
    validate_entry,
)
from .images import (
    SUPPORTED_FORMATS,
    ImageError,
    inspect_image,
    normalize_image,
    sha256_file,
    validate_image,
)
from .model import DeckError, load_workspace

ASSET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_OUTPUT_SUFFIXES = {".png", ".jpg", ".jpeg"}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ImageArgumentParser(argparse.ArgumentParser):
    def error(self, message: str):  # type: ignore[override]
        raise supply.UsageError("usage-error", message)


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--workspace", default=argparse.SUPPRESS, help="deck 工作区目录，默认当前目录")
    p.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="输出 JSON")


def _add_image_output_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--output", default=None, help="输出文件（必须位于工作区 assets/ 下）")
    p.add_argument("--max-width", dest="max_width", type=int, default=None, help="输出最长边像素上限，默认 2400")
    p.add_argument("--overwrite", action="store_true", help="覆盖已存在的输出文件")


def build_image_parser() -> argparse.ArgumentParser:
    parser = ImageArgumentParser(
        prog="deckkit image",
        description="搜索、获取、生成或导入图片素材（只有该命令组会联网）",
    )
    parser.add_argument("--workspace", default=".", help="deck 工作区目录，默认当前目录")
    parser.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="输出 JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="搜索候选图片（只读）")
    _add_common(search)
    search.add_argument("query", help="搜索关键词")
    search.add_argument("--provider", default=None, help="commons 或 openverse，默认读取 images.search_provider")
    search.add_argument("--limit", type=int, default=10, help="返回数量，1 到 20，默认 10")
    search.add_argument("--orientation", default=None, help="landscape、portrait 或 square")
    search.add_argument("--min-width", dest="min_width", type=int, default=0, help="最小宽度像素，默认 0")
    search.add_argument("--license-type", dest="license_type", default="commercial", help="commercial 或 all")

    fetch = sub.add_parser("fetch", help="获取并规范化候选图片，写入 CREDITS")
    _add_common(fetch)
    fetch.add_argument("--provider", default=None, help="commons 或 openverse")
    fetch.add_argument("--id", dest="provider_id", default=None, help="provider 中的图片 ID")
    _add_image_output_args(fetch)
    fetch.add_argument("--asset-id", dest="asset_id", default=None, help="资源 ID（小写字母数字与 . _ -）")

    generate = sub.add_parser("generate", help="调用生成 provider 生成一张图片并写入 CREDITS")
    _add_common(generate)
    generate.add_argument("prompt", help="图片描述，最长 2000 字符")
    generate.add_argument("--provider", default=None, help="inference、openai 或 gemini")
    generate.add_argument("--model", default=None, help="模型名称，默认读取 images.generation_model 或 provider 默认值")
    generate.add_argument("--aspect-ratio", dest="aspect_ratio", default=None, help="宽高比 W:H")
    _add_image_output_args(generate)
    generate.add_argument("--asset-id", dest="asset_id", default=None, help="资源 ID（小写字母数字与 . _ -）")

    import_p = sub.add_parser("import", help="导入本地或 URL 图片并登记 CREDITS")
    _add_common(import_p)
    import_p.add_argument("source", help="本地文件路径或 HTTPS URL")
    import_p.add_argument("--output", default=None, help="输出文件（必须位于工作区 assets/ 下）")
    import_p.add_argument("--kind", default=None, choices=("manual", "reuse", "ai-generated"), help="来源类型")
    import_p.add_argument("--title", default=None, help="标题")
    import_p.add_argument("--creator", default=None, help="作者或创作者")
    import_p.add_argument("--license", dest="license_name", default=None, help="许可名称")
    import_p.add_argument("--license-url", dest="license_url", default=None, help="许可链接")
    import_p.add_argument("--source-url", dest="source_url", default=None, help="来源页面 URL")
    import_p.add_argument("--accessed", default=None, help="访问日期 YYYY-MM-DD")
    import_p.add_argument("--provider", default=None, help="ai-generated 的 provider")
    import_p.add_argument("--model", default=None, help="ai-generated 的模型")
    import_p.add_argument("--prompt", default=None, help="ai-generated 的提示词")
    import_p.add_argument("--limitations", default=None, help="ai-generated 的局限性说明")
    import_p.add_argument("--notes", default=None, help="备注，写入 details")
    import_p.add_argument("--max-width", dest="max_width", type=int, default=None, help="输出最长边像素上限，默认 2400")
    import_p.add_argument("--overwrite", action="store_true", help="覆盖已存在的输出文件")
    return parser


def _json_mode(args: argparse.Namespace, raw: list[str]) -> bool:
    return bool(getattr(args, "json", False) or "--json" in raw)


def _emit_error(json_mode: bool, code: str, message: str, exit_code: int, env: Mapping[str, str]) -> int:
    message = supply.redact_secrets(message, env)
    if json_mode:
        print(
            json.dumps(
                {"ok": False, "error": {"code": code, "message": message}},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"ERROR: {message}", file=sys.stderr)
    return exit_code


def _slugify(value: str) -> str:
    text = value.lower()
    text = re.sub(r"[^a-z0-9._-]+", "-", text)
    text = re.sub(r"-+", "-", text)
    text = text.strip("-._")
    if not text:
        return "asset"
    if not re.match(r"^[a-z0-9]", text):
        text = "asset-" + text.lstrip("._-")
    return text or "asset"


def _validate_asset_id(value: str) -> str:
    text = str(value).strip()
    if not ASSET_ID_RE.match(text):
        raise supply.UsageError(
            "invalid-asset-id",
            "asset-id 只允许小写字母、数字以及 . _ -，且必须以小写字母或数字开头",
        )
    return text


def _resolve_asset_target(workspace_root: Path, output: str) -> tuple[Path, str]:
    workspace_root = workspace_root.resolve()
    assets_dir = (workspace_root / "assets").resolve()
    candidate = Path(output)
    if not candidate.is_absolute():
        candidate = workspace_root / candidate
    target = candidate.resolve()
    try:
        relative = target.relative_to(assets_dir)
    except ValueError:
        raise supply.UsageError("invalid-output", "输出文件必须位于工作区 assets/ 目录下") from None
    if target == assets_dir or not relative.parts:
        raise supply.UsageError("invalid-output", "输出文件必须是 assets/ 下的文件")
    if target.suffix.lower() not in _OUTPUT_SUFFIXES:
        raise supply.UsageError("invalid-output", "输出图片仅支持 .png、.jpg 或 .jpeg 后缀")
    rel = target.relative_to(workspace_root).as_posix()
    return target, rel


def _default_asset_id_from_target(target: Path) -> str:
    derived = _slugify(target.stem)
    if not ASSET_ID_RE.match(derived):
        raise supply.UsageError("invalid-asset-id", f"无法从输出文件名生成合法 asset-id：{target.name}")
    return derived


def _max_width(args: argparse.Namespace, configured: int) -> int:
    value = args.max_width if args.max_width is not None else configured
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise supply.UsageError("invalid-max-width", "max-width 必须是正整数")
    return value


def _preload_credits(workspace_root: Path) -> None:
    load_credits(workspace_root)


def _emit_success(
    json_mode: bool, payload: dict[str, Any], message: str, *, warnings: list[str] | None = None
) -> int:
    if json_mode:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for warning in warnings or []:
            print(f"WARN: {warning}", file=sys.stderr)
        print(message)
    return 0


def _today() -> str:
    return date.today().isoformat()


def _valid_date_text(value: str) -> bool:
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _run_search(args: argparse.Namespace, *, json_mode: bool, env: Mapping[str, str], client) -> int:
    workspace = load_workspace(args.workspace)
    provider = args.provider or workspace.config.images.search_provider
    if provider not in ("commons", "openverse"):
        raise supply.UsageError("invalid-provider", f"不支持的搜索 provider：{provider}")
    if args.orientation not in (None, "landscape", "portrait", "square"):
        raise supply.UsageError("invalid-orientation", "orientation 必须是 landscape、portrait 或 square")
    if args.license_type not in ("commercial", "all"):
        raise supply.UsageError("invalid-license-type", "license-type 必须是 commercial 或 all")
    result = supply.search_images(
        provider,
        args.query,
        limit=args.limit,
        orientation=args.orientation,
        min_width=args.min_width,
        license_type=args.license_type,
        user_agent=workspace.config.images.user_agent,
        client=client,
        env=env,
    )
    if json_mode:
        payload = {
            "ok": True,
            "provider": provider,
            "query": args.query,
            "limit": args.limit,
            "results": [item.to_dict() for item in result.candidates],
            "warnings": result.warnings,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    for warning in result.warnings:
        print(f"WARN: {warning}", file=sys.stderr)
    if not result.candidates:
        print("未找到匹配的图片")
        return 0
    for index, item in enumerate(result.candidates, start=1):
        dimensions = f"{item.width}x{item.height}" if item.width and item.height else "未知"
        print(f"{index}. [{item.provider}] {item.id}")
        print(f"   标题：{item.title}")
        print(f"   作者：{item.creator}")
        print(f"   许可：{item.license}")
        print(f"   许可链接：{item.license_url}")
        print(f"   尺寸：{dimensions}")
        print(f"   页面：{item.landing_url}")
        print(f"   下载：{item.download_url}")
        print(f"   署名：{item.attribution}")
    return 0


def _fetch_entry(
    workspace_root: Path,
    *,
    provider: str,
    candidate: supply.Candidate,
    target: Path,
    asset_rel: str,
    width: int,
    height: int,
    sha256: str,
    accessed: str,
) -> dict[str, Any]:
    provider_name = "wikimedia-commons" if provider == "commons" else "openverse"
    entry: dict[str, Any] = {
        "asset": asset_rel,
        "kind": "web-search",
        "title": candidate.title,
        "creator": candidate.creator,
        "source_url": candidate.landing_url or candidate.download_url,
        "license": candidate.license,
        "license_url": candidate.license_url,
        "accessed": accessed,
        "provider": provider_name,
        "width": width,
        "height": height,
        "sha256": sha256,
    }
    written = upsert_credit(workspace_root, entry)
    return written


def _run_fetch(args: argparse.Namespace, *, json_mode: bool, env: Mapping[str, str], client) -> int:
    workspace = load_workspace(args.workspace)
    config = workspace.config.images
    provider = args.provider
    if provider not in ("commons", "openverse"):
        raise supply.UsageError("invalid-provider", "fetch 需要 --provider commons 或 openverse")
    if not args.provider_id or not str(args.provider_id).strip():
        raise supply.UsageError("missing-id", "fetch 需要 --id PROVIDER_ID")
    max_width = _max_width(args, config.max_width)
    if args.asset_id is not None:
        asset_id = _validate_asset_id(args.asset_id)
        if args.output is not None:
            target, asset_rel = _resolve_asset_target(workspace.root, args.output)
        else:
            target, asset_rel = _resolve_asset_target(workspace.root, f"assets/{asset_id}.png")
    elif args.output is not None:
        target, asset_rel = _resolve_asset_target(workspace.root, args.output)
        asset_id = _default_asset_id_from_target(target)
    else:
        asset_id = _slugify(f"{provider}-{args.provider_id}")
        if not ASSET_ID_RE.match(asset_id):
            raise supply.UsageError("invalid-asset-id", f"无法生成合法 asset-id：{asset_id}")
        target, asset_rel = _resolve_asset_target(workspace.root, f"assets/{asset_id}.png")
    if target.exists() and not args.overwrite:
        raise supply.SupplyError("output-exists", f"输出文件已存在：{asset_rel}（使用 --overwrite 覆盖）", 1)
    _preload_credits(workspace.root)
    warnings: list[str] = []
    if provider == "openverse":
        env_map = os.environ if env is None else env
        client_id = str(env_map.get("OPENVERSE_CLIENT_ID") or "").strip()
        client_secret = str(env_map.get("OPENVERSE_CLIENT_SECRET") or "").strip()
        if not client_id and not client_secret:
            warnings.append(supply.OPENVERSE_ANONYMOUS_WARNING)

    candidate = supply.fetch_image_metadata(
        provider,
        args.provider_id.strip(),
        user_agent=config.user_agent,
        client=client,
        env=env,
    )
    if not supply.license_allowed(candidate.license, candidate.license_url):
        raise supply.ProviderError("license-not-allowed", f"拒绝 NC/ND 或不可用许可：{candidate.license}")
    if not candidate.license_url.strip():
        raise supply.ProviderError("provider-error", "provider 元数据缺少 license_url，无法登记许可链接")
    if not candidate.download_url.strip():
        raise supply.ProviderError("provider-error", "provider 元数据缺少 download_url")
    source_url = candidate.landing_url.strip() or candidate.download_url.strip()
    if not source_url:
        raise supply.ProviderError("provider-error", "provider 元数据缺少来源页面 URL")
    max_bytes = config.max_download_mb * 1024 * 1024
    data = supply.download_image(
        candidate.download_url.strip(),
        user_agent=config.user_agent,
        client=client,
        max_bytes=max_bytes,
        timeout=30.0,
        env=env,
    )
    normalized = normalize_image(data, target, max_width=max_width)
    entry = _fetch_entry(
        workspace.root,
        provider=provider,
        candidate=candidate,
        target=target,
        asset_rel=asset_rel,
        width=normalized.width,
        height=normalized.height,
        sha256=normalized.sha256,
        accessed=_today(),
    )
    payload = {
        "ok": True,
        "provider": provider,
        "asset": entry["asset"],
        "asset_id": asset_id,
        "kind": entry["kind"],
        "credit": entry,
        "output": str(target),
        "width": normalized.width,
        "height": normalized.height,
        "sha256": normalized.sha256,
        "warnings": warnings,
    }
    return _emit_success(
        json_mode,
        payload,
        f"✓ 已获取图片：{entry['asset']}（{normalized.width}x{normalized.height}）并写入 {CREDITS_REL}",
        warnings=warnings,
    )


def _run_generate(
    args: argparse.Namespace,
    *,
    json_mode: bool,
    env: Mapping[str, str],
    client,
    runner,
    which,
) -> int:
    workspace = load_workspace(args.workspace)
    config = workspace.config.images
    prompt = str(args.prompt or "").strip()
    if not prompt:
        raise supply.UsageError("missing-prompt", "generate 需要非空 prompt")
    if len(prompt) > 2000:
        raise supply.UsageError("prompt-too-long", "prompt 最长 2000 字符")
    provider = args.provider or config.generation_provider
    if provider not in supply.DEFAULT_GENERATION_MODELS:
        raise supply.UsageError("invalid-provider", f"不支持的生成 provider：{provider}")
    if args.model is not None and not str(args.model).strip():
        raise supply.UsageError("invalid-model", "model 不能为空")
    model = str(args.model).strip() if args.model is not None else config.generation_model
    max_width = _max_width(args, config.max_width)
    if args.asset_id is not None:
        asset_id = _validate_asset_id(args.asset_id)
    else:
        asset_key = f"{provider}:{model or ''}:{args.aspect_ratio or ''}:{prompt}".encode("utf-8")
        asset_id = _slugify(f"ai-{provider}-{hashlib.sha256(asset_key).hexdigest()[:8]}")
    if args.output is not None:
        target, asset_rel = _resolve_asset_target(workspace.root, args.output)
        if args.asset_id is None:
            asset_id = _default_asset_id_from_target(target)
    else:
        target, asset_rel = _resolve_asset_target(workspace.root, f"assets/{asset_id}.png")
    if target.exists() and not args.overwrite:
        raise supply.SupplyError("output-exists", f"输出文件已存在：{asset_rel}（使用 --overwrite 覆盖）", 1)
    _preload_credits(workspace.root)

    result = supply.generate_image(
        provider,
        prompt,
        model=model,
        aspect_ratio=args.aspect_ratio,
        timeout_sec=config.timeout_sec,
        env=env,
        client=client,
        workspace_root=workspace.root,
        runner=runner,
        which=which,
        max_bytes=config.max_download_mb * 1024 * 1024,
    )
    normalized = normalize_image(result.data, target, max_width=max_width)
    title = re.sub(r"\s+", " ", prompt)[:80] or "AI 生成图片"
    entry = {
        "asset": asset_rel,
        "kind": "ai-generated",
        "title": title,
        "creator": provider,
        "license": result.license,
        "license_url": result.license_url,
        "accessed": _today(),
        "provider": provider,
        "model": result.model,
        "prompt": prompt,
        "limitations": AI_LIMITATIONS,
        "width": normalized.width,
        "height": normalized.height,
        "sha256": normalized.sha256,
    }
    written = upsert_credit(workspace.root, entry)
    payload = {
        "ok": True,
        "provider": provider,
        "model": result.model,
        "asset": written["asset"],
        "asset_id": asset_id,
        "kind": written["kind"],
        "credit": written,
        "output": str(target),
        "width": normalized.width,
        "height": normalized.height,
        "sha256": normalized.sha256,
    }
    return _emit_success(
        json_mode,
        payload,
        f"✓ 已生成图片：{written['asset']}（{normalized.width}x{normalized.height}）并写入 {CREDITS_REL}",
    )


def _require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise supply.UsageError("missing-field", f"import 缺少必需参数：{field}")
    return value.strip()


def _default_import_target(
    workspace_root: Path,
    *,
    source_path: Path | None,
    is_url: bool,
    source_raw: str,
) -> tuple[Path, str]:
    assets_dir = (workspace_root / "assets").resolve()
    if source_path is not None and source_path.is_file():
        try:
            source_path.relative_to(assets_dir)
            return source_path, source_path.relative_to(workspace_root).as_posix()
        except ValueError:
            pass
    if source_path is not None:
        stem = source_path.stem
        suffix = source_path.suffix.lower() if source_path.suffix.lower() in _OUTPUT_SUFFIXES else ".png"
    elif is_url:
        parsed = urllib.parse.urlsplit(source_raw)
        name = Path(urllib.parse.unquote(parsed.path)).name
        stem = Path(name).stem if name else "imported-asset"
        suffix = Path(name).suffix.lower() if Path(name).suffix.lower() in _OUTPUT_SUFFIXES else ".png"
    else:
        stem = "imported-asset"
        suffix = ".png"
    slug = _slugify(stem)
    target = (assets_dir / f"{slug}{suffix}").resolve()
    return target, target.relative_to(workspace_root).as_posix()


def _run_import(
    args: argparse.Namespace,
    *,
    json_mode: bool,
    env: Mapping[str, str],
    client,
) -> int:
    workspace = load_workspace(args.workspace)
    workspace_root = workspace.root.resolve()
    config = workspace.config.images
    max_width = _max_width(args, config.max_width)
    kind = _require_text(args.kind, "--kind")
    if kind not in ("manual", "reuse", "ai-generated"):
        raise supply.UsageError("unknown-credit-kind", f"未知的导入类型：{kind}")
    title = _require_text(args.title, "--title")
    creator = _require_text(args.creator, "--creator")
    license_name = _require_text(args.license_name, "--license")
    accessed = args.accessed.strip() if isinstance(args.accessed, str) else None
    if accessed is not None and not accessed:
        accessed = None
    if accessed is not None and not _valid_date_text(accessed):
        raise supply.UsageError("invalid-date", "accessed 必须是有效的 YYYY-MM-DD 日期")
    if kind in ("manual", "reuse") and accessed is None:
        raise supply.UsageError("missing-field", f"{kind} 需要 --accessed YYYY-MM-DD")
    notes = args.notes.strip() if isinstance(args.notes, str) and args.notes.strip() else None
    source_url_arg = (
        args.source_url.strip() if isinstance(args.source_url, str) and args.source_url.strip() else None
    )
    license_url = args.license_url.strip() if isinstance(args.license_url, str) and args.license_url.strip() else None
    if not supply.license_allowed(license_name, license_url or ""):
        raise supply.UsageError("license-not-allowed", f"拒绝 NC/ND 或不可用许可：{license_name}")
    if kind == "ai-generated":
        provider = _require_text(args.provider, "--provider")
        model = _require_text(args.model, "--model")
        prompt = _require_text(args.prompt, "--prompt")
        limitations = _require_text(args.limitations, "--limitations")
        if not license_url:
            raise supply.UsageError("missing-field", "ai-generated 需要 --license-url")
        if accessed is None:
            accessed = _today()
    else:
        provider = args.provider.strip() if isinstance(args.provider, str) and args.provider.strip() else None
        model = args.model.strip() if isinstance(args.model, str) and args.model.strip() else None
        prompt = args.prompt.strip() if isinstance(args.prompt, str) and args.prompt.strip() else None
        limitations = args.limitations.strip() if isinstance(args.limitations, str) and args.limitations.strip() else None

    source_raw = str(args.source)
    is_url = bool(re.match(r"^https?://", source_raw, re.IGNORECASE))
    source_path: Path | None = None
    if is_url:
        if source_url_arg is None:
            source_url_arg = source_raw
    else:
        candidate = Path(source_raw)
        if not candidate.is_absolute():
            candidate = workspace_root / candidate
        source_path = candidate.resolve()
        if not source_path.exists() or not source_path.is_file():
            raise supply.UsageError("source-not-found", f"源文件不存在：{source_raw}")
    if kind in ("manual", "reuse") and not source_url_arg and not notes:
        raise supply.UsageError("missing-field", f"{kind} 需要 --source-url 或 --notes")

    if args.output is not None:
        target, asset_rel = _resolve_asset_target(workspace_root, args.output)
    else:
        target, asset_rel = _default_import_target(
            workspace_root,
            source_path=source_path,
            is_url=is_url,
            source_raw=source_raw,
        )
        target, asset_rel = _resolve_asset_target(workspace_root, asset_rel)
    registration_only = source_path is not None and source_path == target
    if not registration_only and target.exists() and not args.overwrite:
        raise supply.SupplyError("output-exists", f"输出文件已存在：{asset_rel}（使用 --overwrite 覆盖）", 1)
    _preload_credits(workspace_root)

    if registration_only:
        assert source_path is not None
        info = validate_image(source_path, allowed_formats=SUPPORTED_FORMATS)
        width, height = info.width, info.height
        if info.exif_orientation in {5, 6, 7, 8}:
            width, height = height, width
        sha256 = sha256_file(source_path)
    else:
        if is_url:
            data = supply.download_image(
                source_raw,
                user_agent=config.user_agent,
                client=client,
                max_bytes=config.max_download_mb * 1024 * 1024,
                timeout=30.0,
                env=env,
            )
            normalized = normalize_image(data, target, max_width=max_width)
        else:
            assert source_path is not None
            normalized = normalize_image(source_path, target, max_width=max_width)
        width, height, sha256 = normalized.width, normalized.height, normalized.sha256

    entry: dict[str, Any] = {
        "asset": asset_rel,
        "kind": kind,
        "title": title,
        "creator": creator,
    }
    if source_url_arg:
        entry["source_url"] = source_url_arg
    entry["license"] = license_name
    if license_url:
        entry["license_url"] = license_url
    entry["accessed"] = accessed
    if provider:
        entry["provider"] = provider
    if model:
        entry["model"] = model
    if prompt:
        entry["prompt"] = prompt
    if limitations:
        entry["limitations"] = limitations
    if notes:
        entry["details"] = notes
    entry["width"] = width
    entry["height"] = height
    entry["sha256"] = sha256
    issues = validate_entry(entry)
    if issues:
        raise supply.UsageError(issues[0].code, issues[0].message)
    written = upsert_credit(workspace_root, entry)
    payload = {
        "ok": True,
        "kind": written["kind"],
        "asset": written["asset"],
        "credit": written,
        "output": str(target),
        "width": width,
        "height": height,
        "sha256": sha256,
    }
    return _emit_success(
        json_mode,
        payload,
        f"✓ 已导入图片：{written['asset']}（{width}x{height}）并写入 {CREDITS_REL}",
    )


def image_main(
    argv: list[str] | None = None,
    *,
    client=None,
    env: Mapping[str, str] | None = None,
    runner: Callable[..., Any] | None = None,
    which: Callable[[str], str | None] | None = None,
) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    env_map = os.environ if env is None else env
    json_mode = "--json" in raw
    parser = build_image_parser()
    try:
        args = parser.parse_args(raw)
        json_mode = _json_mode(args, raw)
        if args.command == "search":
            return _run_search(args, json_mode=json_mode, env=env_map, client=client)
        if args.command == "fetch":
            return _run_fetch(args, json_mode=json_mode, env=env_map, client=client)
        if args.command == "generate":
            return _run_generate(
                args,
                json_mode=json_mode,
                env=env_map,
                client=client,
                runner=runner,
                which=which,
            )
        if args.command == "import":
            return _run_import(args, json_mode=json_mode, env=env_map, client=client)
        raise supply.UsageError("usage-error", f"未知命令：{args.command}")
    except supply.UsageError as exc:
        return _emit_error(json_mode, exc.code, exc.message, 2, env_map)
    except CreditsError as exc:
        return _emit_error(json_mode, getattr(exc, "code", "invalid-credits"), str(exc), 1, env_map)
    except ImageError as exc:
        return _emit_error(json_mode, getattr(exc, "code", "invalid-image"), str(exc), 1, env_map)
    except supply.SupplyError as exc:
        return _emit_error(json_mode, exc.code, exc.message, exc.exit_code, env_map)
    except DeckError as exc:
        return _emit_error(json_mode, "config-error", str(exc), 2, env_map)
