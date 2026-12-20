from __future__ import annotations

import unittest
from pathlib import Path

from deckkit.checks import check_workspace, contrast_ratio, has_errors
from deckkit.model import load_workspace
from tests.helpers import WorkspaceCase


class ChecksTests(WorkspaceCase):
    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self):
        return {issue.code for issue in self._issues()}

    def test_template_passes(self) -> None:
        issues = self._issues()
        self.assertFalse(has_errors(issues), [issue.to_dict() for issue in issues])

    def test_missing_notes(self) -> None:
        self.replace_slide("02-bullets.md", "notes: 强调 claim 不是标题的同义词，它是听众离开时唯一需要记住的句子。\n", "")
        issues = self._issues()
        self.assertTrue(any(i.code == "missing-notes" and i.path == "slides/02-bullets.md" for i in issues))

    def test_missing_claim(self) -> None:
        self.replace_slide("02-bullets.md", "claim: 一页一个主张，证据紧随其后\n", "")
        self.assertIn("missing-claim", self._codes())

    def test_placeholder_detected(self) -> None:
        self.replace_slide("02-bullets.md", "- 视觉层级服务于阅读顺序", "- 视觉层级服务于阅读顺序 TODO")
        self.assertIn("placeholder", self._codes())

    def test_bullets_overflow(self) -> None:
        lines = "\n".join(f"- 这是一条非常长的要点，用来触发内容区溢出检查，需要反复出现很多文字。" for _ in range(20))
        self.write_slide(
            "02-bullets.md",
            f"---\ntype: bullets\ntitle: 溢出\nclaim: 会溢出\nnotes: n\n---\n{lines}\n",
        )
        self.assertIn("text-overflow", self._codes())

    def test_title_overflow(self) -> None:
        long_title = "这是一个非常长的标题" * 8
        self.replace_slide("02-bullets.md", "title: 每页只回答一个问题", f"title: {long_title}")
        self.assertIn("title-overflow", self._codes())

    def test_low_contrast(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(theme.read_text(encoding="utf-8").replace('text: "#111827"', 'text: "#EEEEEE"'), encoding="utf-8")
        self.assertIn("low-contrast", self._codes())

    def test_contrast_ratio_extremes(self) -> None:
        self.assertAlmostEqual(contrast_ratio((0, 0, 0), (255, 255, 255)), 21.0, places=1)

    def test_small_font(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(theme.read_text(encoding="utf-8").replace("body: 18", "body: 8"), encoding="utf-8")
        self.assertIn("small-font", self._codes())

    def test_invalid_color(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(theme.read_text(encoding="utf-8").replace('accent: "#2563EB"', 'accent: "blue"'), encoding="utf-8")
        self.assertIn("invalid-color", self._codes())

    def test_too_many_slides(self) -> None:
        config = self.root / "deck.yaml"
        config.write_text(config.read_text(encoding="utf-8").replace("max_slides: 20", "max_slides: 2"), encoding="utf-8")
        self.assertIn("too-many-slides", self._codes())

    def test_missing_image(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image\ntitle: 缺图\nclaim: 图片应存在\nnotes: n\nimage: assets/nope.png\n---\n",
        )
        self.assertIn("missing-image", self._codes())

    def test_table_too_dense(self) -> None:
        rows = "\n".join(f"| 行 {i} | 值 {i} |" for i in range(8))
        self.write_slide(
            "02-bullets.md",
            f"---\ntype: table\ntitle: 稠密表格\nclaim: c\nnotes: n\n---\n| 列 A | 列 B |\n| --- | --- |\n{rows}\n",
        )
        self.assertIn("table-too-dense", self._codes())

    def test_parse_error_reported(self) -> None:
        self.write_slide("02-bullets.md", "---\ntype: nope\n---\n")
        issues = self._issues()
        self.assertTrue(any(i.code == "parse-error" and i.path == "slides/02-bullets.md" for i in issues))


if __name__ == "__main__":
    unittest.main()
