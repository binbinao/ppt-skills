"""deckkit 命令行入口。"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .checks import check_workspace, has_errors
from .model import DeckError, load_workspace
from .preview import PreviewError, render_preview
from .renderer import build_deck


def template_dir() -> Path:
    return Path(__file__).resolve().parent / "templates" / "workspace"


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.target).resolve()
    if target.exists() and any(target.iterdir()):
        if (target / "deck.yaml").exists() or (target / "slides").exists():
            print(f"拒绝覆盖：{target} 已经有 deck.yaml 或 slides/", file=sys.stderr)
            return 1
    target.mkdir(parents=True, exist_ok=True)
    source = template_dir()
    if not source.is_dir():
        print(f"找不到工作区模板：{source}", file=sys.stderr)
        return 1
    shutil.copytree(source, target, dirs_exist_ok=True)
    print(f"已初始化 deck 工作区：{target}")
    print("下一步：编辑 slides/*.md，然后运行 deckkit check、deckkit build、deckkit render")
    return 0


def _print_issues(issues) -> None:
    for issue in issues:
        marker = "ERROR" if issue.severity == "error" else "WARN"
        location = f" ({issue.path})" if issue.path else ""
        print(f"{marker} [{issue.code}]{location}: {issue.message}")


def cmd_check(args: argparse.Namespace) -> int:
    workspace = load_workspace(args.workspace)
    issues = check_workspace(workspace)
    if args.json:
        payload = {
            "ok": not has_errors(issues),
            "errors": sum(1 for issue in issues if issue.severity == "error"),
            "warnings": sum(1 for issue in issues if issue.severity == "warning"),
            "issues": [issue.to_dict() for issue in issues],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_issues(issues)
        errors = sum(1 for issue in issues if issue.severity == "error")
        warnings = sum(1 for issue in issues if issue.severity == "warning")
        if errors:
            print(f"✗ 检查失败：{errors} 个 error，{warnings} 个 warning")
        else:
            print(f"✓ 检查通过：{warnings} 个 warning")
    return 1 if has_errors(issues) else 0


def _checked_workspace(path: str):
    workspace = load_workspace(path)
    issues = check_workspace(workspace)
    if has_errors(issues):
        _print_issues(issues)
        return None
    return workspace


def cmd_build(args: argparse.Namespace) -> int:
    workspace = _checked_workspace(args.workspace)
    if workspace is None:
        return 2
    result = build_deck(workspace)
    print(f"✓ 已生成 {result.path}（{result.slide_count} 页）")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    workspace = _checked_workspace(args.workspace)
    if workspace is None:
        return 2
    result = build_deck(workspace)
    pages = render_preview(result.path, dpi=args.dpi)
    print(f"✓ 已生成 {result.path}")
    for page in pages:
        print(f"  {page}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="deckkit", description="声明式 PPT 工作区：检查、构建与预览")
    parser.add_argument("--version", action="version", version=f"deckkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init_parser = sub.add_parser("init", help="初始化一个新的 deck 工作区")
    init_parser.add_argument("target", nargs="?", default=".", help="目标目录，默认当前目录")
    init_parser.set_defaults(func=cmd_init)

    check_parser = sub.add_parser("check", help="运行确定性检查")
    check_parser.add_argument("workspace", nargs="?", default=".", help="deck 工作区目录")
    check_parser.add_argument("--json", action="store_true", help="输出 JSON")
    check_parser.set_defaults(func=cmd_check)

    build_parser_ = sub.add_parser("build", help="检查并生成 .pptx")
    build_parser_.add_argument("workspace", nargs="?", default=".", help="deck 工作区目录")
    build_parser_.set_defaults(func=cmd_build)

    render_parser = sub.add_parser("render", help="检查、生成 .pptx 并渲染 PNG 预览")
    render_parser.add_argument("workspace", nargs="?", default=".", help="deck 工作区目录")
    render_parser.add_argument("--dpi", type=int, default=100, help="预览图 DPI，默认 100")
    render_parser.set_defaults(func=cmd_render)

    image_parser = sub.add_parser(
        "image",
        help="搜索、获取、生成或导入图片素材（联网命令）",
        add_help=False,
    )
    image_parser.set_defaults(func=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] == "image":
        from .image_cli import image_main

        return int(image_main(raw[1:]))
    parser = build_parser()
    args = parser.parse_args(raw)
    try:
        return int(args.func(args))
    except DeckError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except PreviewError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
