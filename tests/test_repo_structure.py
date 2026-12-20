from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BUCKETS = ("deck", "productivity", "misc")


def _frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        raise AssertionError(f"缺少 frontmatter: {path}")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise AssertionError(f"frontmatter 不是 mapping: {path}")
    return data


class RepoStructureTests(unittest.TestCase):
    def test_skills_have_frontmatter_and_metadata(self) -> None:
        skill_dirs = sorted(
            path
            for bucket in BUCKETS
            for path in (ROOT / "skills" / bucket).iterdir()
            if path.is_dir() and (path / "SKILL.md").exists()
        )
        self.assertGreater(len(skill_dirs), 0)
        for skill_dir in skill_dirs:
            meta = _frontmatter(skill_dir / "SKILL.md")
            self.assertEqual(meta.get("name"), skill_dir.name, skill_dir)
            self.assertTrue(str(meta.get("description", "")).strip(), skill_dir)

            openai_path = skill_dir / "agents" / "openai.yaml"
            self.assertTrue(openai_path.exists(), openai_path)
            openai = yaml.safe_load(openai_path.read_text(encoding="utf-8")) or {}
            interface = openai.get("interface") or {}
            self.assertTrue(interface.get("display_name"), openai_path)
            self.assertTrue(interface.get("short_description"), openai_path)

            user_invoked = bool(meta.get("disable-model-invocation"))
            policy = openai.get("policy") or {}
            allow_implicit = policy.get("allow_implicit_invocation")
            self.assertEqual(
                user_invoked,
                allow_implicit is False,
                f"invocation 不一致: {skill_dir.relative_to(ROOT)}",
            )

    def test_plugin_manifest_matches_skills(self) -> None:
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        listed = {entry.removeprefix("./") for entry in manifest["skills"]}
        actual = {
            str((skill_dir / "SKILL.md").parent.relative_to(ROOT)).replace("\\", "/")
            for bucket in BUCKETS
            for skill_dir in (ROOT / "skills" / bucket).iterdir()
            if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists()
        }
        self.assertEqual(listed, actual)

    def test_readmes_link_every_skill(self) -> None:
        top = (ROOT / "README.md").read_text(encoding="utf-8")
        for bucket in BUCKETS:
            bucket_readme = (ROOT / "skills" / bucket / "README.md").read_text(encoding="utf-8")
            for skill_dir in sorted((ROOT / "skills" / bucket).iterdir()):
                if not (skill_dir / "SKILL.md").exists():
                    continue
                self.assertIn(
                    f"./skills/{bucket}/{skill_dir.name}/SKILL.md",
                    top,
                    f"顶层 README 缺少 {skill_dir.name}",
                )
                self.assertIn(
                    f"./{skill_dir.name}/SKILL.md",
                    bucket_readme,
                    f"{bucket} README 缺少 {skill_dir.name}",
                )

    def test_no_em_dash_in_text_assets(self) -> None:
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or any(part in {".git", "__pycache__"} for part in path.parts):
                continue
            if path.suffix not in {".md", ".py", ".yaml", ".yml", ".toml"}:
                continue
            if "\u2014" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])

    def test_plugin_icon_is_square_png(self) -> None:
        icon = ROOT / ".claude-plugin" / "icon.png"
        self.assertTrue(icon.exists())
        from PIL import Image

        with Image.open(icon) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.width, image.height)


if __name__ == "__main__":
    unittest.main()
