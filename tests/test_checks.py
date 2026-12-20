from __future__ import annotations

import unittest
from pathlib import Path

from deckkit.checks import check_workspace, contrast_ratio, has_errors
from deckkit.model import DeckError, load_workspace
from tests.helpers import WorkspaceCase


class ChecksTests(WorkspaceCase):
    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self):
        return {issue.code for issue in self._issues()}

    def _set_checks(self, yaml_block: str) -> None:
        config = self.root / "deck.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "\nchecks:\n" + yaml_block, encoding="utf-8")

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

    def test_table_font_is_validated(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(theme.read_text(encoding="utf-8").replace("table: 16", "table: 8"), encoding="utf-8")
        self.assertIn("small-font", self._codes())

    def test_invalid_font_reported(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(theme.read_text(encoding="utf-8").replace('heading: "PingFang SC"', 'heading: ""'), encoding="utf-8")
        self.assertIn("invalid-font", self._codes())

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

    def test_table_too_dense_can_be_disabled(self) -> None:
        rows = "\n".join(f"| 行 {i} | 值 {i} |" for i in range(8))
        self.write_slide(
            "02-bullets.md",
            f"---\ntype: table\ntitle: 稠密表格\nclaim: c\nnotes: n\n---\n| 列 A | 列 B |\n| --- | --- |\n{rows}\n",
        )
        self._set_checks("  max_table_rows: false\n")
        self.assertNotIn("table-too-dense", self._codes())

    def test_table_cell_width_warning_is_visual_width(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: table\ntitle: 宽单元格\nclaim: c\nnotes: n\n---\n"
            "| 列 | 注 |\n| --- | --- |\n| " + "a" * 70 + " | x |\n",
        )
        self.assertNotIn("table-cell-long", self._codes())
        self.write_slide(
            "02-bullets.md",
            "---\ntype: table\ntitle: 宽单元格\nclaim: c\nnotes: n\n---\n"
            "| 列 | 注 |\n| --- | --- |\n| " + "汉" * 41 + " | x |\n",
        )
        self.assertIn("table-cell-long", self._codes())

    def test_table_overflow(self) -> None:
        row = "| " + " | ".join("表格内容" * 8 for _ in range(5)) + " |"
        rows = "\n".join(row for _ in range(5))
        self.write_slide(
            "02-bullets.md",
            "---\ntype: table\ntitle: 溢出表格\nclaim: c\nnotes: n\n---\n"
            "| 一 | 二 | 三 | 四 | 五 |\n| --- | --- | --- | --- | --- |\n" + rows + "\n",
        )
        self.assertIn("table-overflow", self._codes())

    def test_max_bullets_counts_two_column_total_and_can_disable(self) -> None:
        self._set_checks("  max_bullets: 5\n")
        self.assertIn("too-many-bullets", self._codes())
        config = self.root / "deck.yaml"
        config.write_text(config.read_text(encoding="utf-8").replace("max_bullets: 5", "max_bullets: false"), encoding="utf-8")
        self.assertNotIn("too-many-bullets", self._codes())

    def test_max_title_lines_can_be_configured(self) -> None:
        title = "这是一个刚好两行的标题" * 3
        self.replace_slide("02-bullets.md", "title: 每页只回答一个问题", f"title: {title}")
        self.assertNotIn("title-overflow", self._codes())
        self._set_checks("  max_title_lines: 1\n")
        self.assertIn("title-overflow", self._codes())

    def test_title_overflow_uses_section_font_on_title_slide(self) -> None:
        title = "长" * 45
        self.write_slide(
            "01-title.md",
            f"---\ntype: title\ntitle: {title}\nnotes: n\n---\n",
        )
        self.assertIn("title-overflow", self._codes())

    def test_invalid_checks_value_raises(self) -> None:
        self._set_checks("  max_bullets: 很多\n")
        with self.assertRaises(DeckError):
            load_workspace(self.root)

    def test_parse_error_reported(self) -> None:
        self.write_slide("02-bullets.md", "---\ntype: nope\n---\n")
        issues = self._issues()
        self.assertTrue(any(i.code == "parse-error" and i.path == "slides/02-bullets.md" for i in issues))


if __name__ == "__main__":
    unittest.main()
