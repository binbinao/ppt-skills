from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from deckkit.checks import check_workspace, contrast_ratio, has_errors
from deckkit.model import DeckError, load_workspace
from tests.helpers import WorkspaceCase, strip_visual_theme


class ChecksTests(WorkspaceCase):
    def setUp(self) -> None:
        super().setUp()
        strip_visual_theme(self.root)
        self._set_checks(
            "  max_low_density_ratio: 0.15\n"
            "  max_consecutive_text_pages: 2\n"
            "  min_visual_page_ratio: 0.4\n"
            "  min_bullet_chars: 12\n"
        )

    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self):
        return {issue.code for issue in self._issues()}

    def _set_checks(self, yaml_block: str) -> None:
        config = self.root / "deck.yaml"
        base = config.read_text(encoding="utf-8").split("\nchecks:", 1)[0].rstrip()
        config.write_text(base + "\nchecks:\n" + yaml_block, encoding="utf-8")

    def _clear_slides(self) -> None:
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()

    def _replace_deck(self, types: list[str]) -> None:
        self._clear_slides()
        bodies = {
            "title": "---\ntype: title\ntitle: 封面\nnotes: n\n---\n\n",
            "closing": "---\ntype: closing\ntitle: 结尾\nnotes: n\n---\n\n",
            "section": "---\ntype: section\ntitle: 过渡页\nnotes: n\n---\n\n",
            "statement": "---\ntype: statement\ntitle: 观点\ntext: 一句话\nclaim: 一句话主张\nnotes: n\n---\n\n",
            "quote": "---\ntype: quote\ntitle: 引语\nquote: 引用内容\nattribution: 某人\nclaim: 引用说明\nnotes: n\n---\n\n",
            "big_number": "---\ntype: big_number\ntitle: 数字\nclaim: 数字主张\nvalue: 42%\nlabel: 指标\nnotes: n\n---\n\n",
            "bullets": "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- 这是一条足够长的要点内容\n",
            "two_column": "---\ntype: two_column\ntitle: 双栏\nclaim: 双栏主张\nnotes: n\n---\n\n## 左栏\n- 这是一条足够长的要点内容\n\n## 右栏\n- 这是一条足够长的要点内容\n",
            "process": "---\ntype: process\ntitle: 流程\nclaim: 流程主张\nnotes: n\ndirection: horizontal\n---\n\n## 开始\n说明一\n\n## 结束\n说明二\n",
            "metrics": "---\ntype: metrics\ntitle: 指标\nclaim: 指标主张\nnotes: n\nsource: 内部数据\n---\n\n- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
            "table": "---\ntype: table\ntitle: 表格\nclaim: 表格主张\nnotes: n\n---\n\n| 列 A | 列 B |\n| --- | --- |\n| 内容 | 内容 |\n",
            "chart": "---\ntype: chart\ntitle: 图表\nclaim: 图表主张\nnotes: n\nsource: 内部数据\n---\n\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 2 |\n",
            "cards": "---\ntype: cards\ntitle: 卡片\nclaim: 卡片主张\nnotes: n\ncolumns: 2\n---\n\n## 一\n- 这是一条足够长的要点内容\n\n## 二\n- 这是一条足够长的要点内容\n",
            "image": "---\ntype: image\ntitle: 图片\nclaim: 图片主张\nnotes: n\nimage: assets/pic.png\n---\n\n",
            "image_text": "---\ntype: image_text\ntitle: 图文\nclaim: 图文主张\nnotes: n\nimage: assets/pic.png\nalt: 配图说明\ncaption: 图注\n---\n\n- 这是一条足够长的要点内容\n",
        }
        if "image" in types or "image_text" in types:
            (self.root / "assets").mkdir(exist_ok=True)
            (self.root / "assets" / "pic.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        for index, slide_type in enumerate(types, 1):
            self.write_slide(f"{index:02d}-{slide_type}.md", bodies[slide_type])

    def test_low_density_ratio_counts_types_and_rounding(self) -> None:
        self._replace_deck(["section", "statement", "quote", "big_number", "bullets", "bullets", "bullets"])
        self._set_checks("  max_low_density_ratio: 0.3\n")
        issue = next(issue for issue in self._issues() if issue.code == "low-density-ratio")
        self.assertEqual(issue.severity, "error")

    def test_low_density_ratio_boundary_and_excludes_title_and_closing(self) -> None:
        self._replace_deck(["section", "bullets"])
        self.assertNotIn("low-density-ratio", self._codes())
        self._replace_deck(["section", "section", "bullets"])
        self.assertIn("low-density-ratio", self._codes())
        self._replace_deck(["title", "closing", "section", "statement", "bullets", "bullets", "process", "table"])
        self.assertIn("low-density-ratio", self._codes())

    def test_consecutive_text_pages_warning_boundary_and_reset(self) -> None:
        self._replace_deck(["bullets", "bullets"])
        self.assertNotIn("consecutive-text-pages", self._codes())
        self._replace_deck(["bullets", "two_column", "bullets"])
        issue = next(issue for issue in self._issues() if issue.code == "consecutive-text-pages")
        self.assertEqual(issue.severity, "warning")
        self._replace_deck(["bullets", "bullets", "section", "bullets", "bullets"])
        self.assertNotIn("consecutive-text-pages", self._codes())

    def test_visual_page_ratio_boundaries_and_few_content_pages(self) -> None:
        self._replace_deck(["title", "bullets", "bullets", "bullets", "closing"])
        self.assertNotIn("visual-page-ratio", self._codes())
        self._replace_deck(["bullets", "process", "metrics", "bullets"])
        self.assertNotIn("visual-page-ratio", self._codes())
        self._replace_deck(["bullets", "bullets", "bullets", "process", "metrics"])
        self.assertNotIn("visual-page-ratio", self._codes())
        self._replace_deck(["bullets", "process", "bullets", "bullets"])
        issue = next(issue for issue in self._issues() if issue.code == "visual-page-ratio")
        self.assertEqual(issue.severity, "warning")

    def test_visual_page_ratio_counts_all_hard_visual_types(self) -> None:
        self._set_checks("  min_visual_page_ratio: 0.8\n")
        self._replace_deck(["bullets", "chart", "table", "image", "image_text", "cards", "process", "metrics"])
        self.assertNotIn("visual-page-ratio", self._codes())

    def test_short_bullet_boundary_and_width_units(self) -> None:
        self._replace_deck(["bullets"])
        self.assertNotIn("short-bullet", self._codes())
        self.write_slide("01-bullets.md", "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- 这是一条足够长的要点内\n")
        issue = next(issue for issue in self._issues() if issue.code == "short-bullet")
        self.assertEqual(issue.severity, "warning")
        self.write_slide("01-bullets.md", "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- " + "a" * 20 + "\n")
        self.assertIn("short-bullet", self._codes())
        self.write_slide("01-bullets.md", "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- " + "a" * 22 + "\n")
        self.assertNotIn("short-bullet", self._codes())
        self._replace_deck(["two_column"])
        self.write_slide(
            "01-two_column.md",
            "---\ntype: two_column\ntitle: 双栏\nclaim: 双栏主张\nnotes: n\n---\n\n## 左栏\n- 这是一条足够长的要点内容\n\n## 右栏\n- 短\n",
        )
        self.assertIn("short-bullet", self._codes())

    def test_rhythm_rules_disabled_with_false_and_null(self) -> None:
        self._replace_deck(["section", "section", "bullets", "bullets", "bullets", "bullets"])
        self.write_slide("06-bullets.md", "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- 短\n")
        codes = self._codes()
        for code in ("low-density-ratio", "consecutive-text-pages", "visual-page-ratio", "short-bullet"):
            self.assertIn(code, codes)
        for value in ("false", "null"):
            self._set_checks(
                f"  max_low_density_ratio: {value}\n"
                f"  max_consecutive_text_pages: {value}\n"
                f"  min_visual_page_ratio: {value}\n"
                f"  min_bullet_chars: {value}\n"
            )
            issues = self._issues()
            self.assertFalse(has_errors(issues), [issue.to_dict() for issue in issues])
            codes = {issue.code for issue in issues}
            for code in ("low-density-ratio", "consecutive-text-pages", "visual-page-ratio", "short-bullet"):
                self.assertNotIn(code, codes)

    def test_rhythm_check_numeric_overrides(self) -> None:
        self._replace_deck(["section", "section", "bullets", "bullets", "bullets", "bullets"])
        self._set_checks("  max_low_density_ratio: 0.5\n")
        self.assertNotIn("low-density-ratio", self._codes())

        self._replace_deck(["bullets", "bullets", "bullets"])
        self._set_checks("  max_consecutive_text_pages: 3\n")
        self.assertNotIn("consecutive-text-pages", self._codes())

        self._replace_deck(["bullets", "process", "metrics", "bullets"])
        self._set_checks("  min_visual_page_ratio: 0.6\n")
        self.assertIn("visual-page-ratio", self._codes())

        self._replace_deck(["bullets"])
        self._set_checks("  min_bullet_chars: 20\n")
        self.assertIn("short-bullet", self._codes())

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

    def test_theme_layout_tokens_and_border_validation(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: bullets\ntitle: 旧主题\nclaim: 缺省 token 保持兼容\nnotes: n\n---\n- 要点一\n- 要点二\n",
        )
        self.assertFalse(has_errors(self._issues()))
        theme = self.root / "theme.yaml"
        theme.write_text(
            theme.read_text(encoding="utf-8") + "\nlayout:\n  margin_x: 1.0\n  gap: 0.6\n",
            encoding="utf-8",
        )
        self.assertFalse(has_errors(self._issues()))
        theme.write_text(
            theme.read_text(encoding="utf-8").replace("margin_x: 1.0", "margin_x: -1"),
            encoding="utf-8",
        )
        self.assertIn("invalid-layout", self._codes())
        theme.write_text(
            theme.read_text(encoding="utf-8")
            .replace("margin_x: -1", "margin_x: 1.0")
            .replace('accent: "#2563EB"', 'accent: "#2563EB"\n  border: nope'),
            encoding="utf-8",
        )
        self.assertIn("invalid-color", self._codes())

    def test_image_text_checks(self) -> None:
        (self.root / "assets").mkdir(exist_ok=True)
        (self.root / "assets" / "pic.png").write_bytes(b"not-an-image-needed-for-check")
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/pic.png\n---\n- 要点一\n- 要点二\n",
        )
        codes = self._codes()
        self.assertIn("missing-alt", codes)
        self.assertNotIn("missing-image", codes)
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/pic.png\nalt: 图示\n---\n"
            + "\n".join(f"- 要点 {i}" for i in range(5))
            + "\n",
        )
        self.assertIn("too-many-bullets", self._codes())
        long_item = "- " + "这是一条很长的说明文字用来触发文字栏溢出检查" * 4
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/pic.png\nalt: 图示\ncaption: 图片说明\n---\n"
            + "\n".join([long_item] * 4)
            + "\n",
        )
        self.assertIn("text-overflow", self._codes())
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/nope.png\n---\n- 要点\n",
        )
        self.assertIn("missing-image", self._codes())

    def test_cards_checks(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: cards\ntitle: 卡片页\nclaim: 并列维度\nnotes: n\ncolumns: 3\n---\n"
            "## 一\n短说明\n\n## 二\n短说明\n",
        )
        codes = self._codes()
        self.assertIn("card-count-mismatch", codes)
        self.write_slide(
            "02-bullets.md",
            "---\ntype: cards\ntitle: 卡片页\nclaim: 并列维度\nnotes: n\ncolumns: 2\n---\n"
            "## 一\n\n## 二\n- 要点一\n- 要点二\n- 要点三\n",
        )
        codes = self._codes()
        self.assertIn("empty-card", codes)
        self.assertIn("too-many-bullets", codes)
        self.write_slide(
            "02-bullets.md",
            "---\ntype: cards\ntitle: 卡片页\nclaim: 并列维度\nnotes: n\ncolumns: 3\n---\n"
            "## 这是一个非常长的卡片标题会超过一行\n短说明\n\n## 二\n"
            + "很长的说明文字" * 90
            + "\n\n## 三\n短说明\n",
        )
        codes = self._codes()
        self.assertIn("card-title-long", codes)
        self.assertIn("text-overflow", codes)

    def test_process_checks(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: process\ntitle: 流程\nclaim: c\nnotes: n\n---\n## 仅一步\n说明\n",
        )
        self.assertIn("step-count", self._codes())
        self.write_slide(
            "02-bullets.md",
            "---\ntype: process\ntitle: 流程\nclaim: c\nnotes: n\n---\n## 一\n\n## 二\n说明\n",
        )
        self.assertIn("empty-step", self._codes())
        long_note = "这是一条很长的步骤说明文字，用来触发行数和高度检查" * 8
        steps = "\n\n".join(f"## 步骤 {i}\n{long_note}" for i in range(5))
        self.write_slide(
            "02-bullets.md",
            f"---\ntype: process\ntitle: 流程\nclaim: c\nnotes: n\n---\n{steps}\n",
        )
        codes = self._codes()
        self.assertIn("step-note-long", codes)
        self.assertIn("text-overflow", codes)

    def test_metrics_checks(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\n---\n- 42 | 指标\n",
        )
        codes = self._codes()
        self.assertIn("metric-count", codes)
        self.assertIn("missing-source", codes)
        self.write_slide(
            "02-bullets.md",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\nsource: 示例\n---\n"
            "- 1234567890123 | 指标一 | 说明\n- 18% | 指标二\n",
        )
        self.assertIn("metric-too-long", self._codes())
        long_value = "1" * 80
        self.write_slide(
            "02-bullets.md",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\nsource: 示例\n---\n"
            f"- {long_value} | 指标一 | 说明\n- 18% | 指标二\n",
        )
        self.assertIn("text-overflow", self._codes())

    def test_two_column_ratio_and_panel_checks(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: two_column\ntitle: 两栏\nclaim: c\nnotes: n\n"
            "ratio: 60:40\nvariant: panel\n---\n## 左\n- 要点\n\n## 右\n- 要点\n",
        )
        self.assertFalse(has_errors(self._issues()))
        self.write_slide(
            "02-bullets.md",
            "---\ntype: two_column\ntitle: 两栏\nclaim: c\nnotes: n\n"
            "ratio: 20:80\n---\n## 左\n- 要点\n\n## 右\n- 要点\n",
        )
        self.assertIn("parse-error", self._codes())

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

    def test_hidden_slides_do_not_count_toward_max(self) -> None:
        config = self.root / "deck.yaml"
        config.write_text(config.read_text(encoding="utf-8").replace("max_slides: 20", "max_slides: 7"), encoding="utf-8")
        self.write_slide(
            "08-appendix.md",
            "---\ntype: closing\ntitle: 附录\nnotes: 备答页\nhidden: true\n---\n",
        )
        self.assertNotIn("too-many-slides", self._codes())
        self.replace_slide("08-appendix.md", "hidden: true\n", "")
        self.assertIn("too-many-slides", self._codes())

    def test_dark_section_without_tokens_fails(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(
            theme.read_text(encoding="utf-8").replace('  section_bg: "#111827"\n  on_section: "#FFFFFF"\n', ""),
            encoding="utf-8",
        )
        self.write_slide(
            "02-bullets.md",
            "---\ntype: section\ntitle: 暗色章节\ndark: true\nnotes: n\n---\n",
        )
        self.assertIn("invalid-color", self._codes())

    def test_dark_section_with_tokens_passes(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: section\ntitle: 暗色章节\ndark: true\nnotes: n\n---\n",
        )
        codes = self._codes()
        self.assertNotIn("invalid-color", codes)
        self.assertNotIn("low-contrast", codes)

    def test_dark_section_low_contrast_fails(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(
            theme.read_text(encoding="utf-8").replace('on_section: "#FFFFFF"', 'on_section: "#111827"'),
            encoding="utf-8",
        )
        self.write_slide(
            "02-bullets.md",
            "---\ntype: section\ntitle: 暗色章节\ndark: true\nnotes: n\n---\n",
        )
        self.assertIn("low-contrast", self._codes())

    def test_missing_font_warns_only(self) -> None:
        with patch("deckkit.fontscan.available_fonts", return_value={"arial"}):
            issues = self._issues()
        self.assertTrue(any(i.code == "font-missing" and i.severity == "warning" for i in issues))
        self.assertFalse(has_errors(issues))

    def test_chart_highlight_not_a_category_is_parse_error(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: chart\ntitle: 高亮\nclaim: c\nnotes: n\nhighlight: 没有\n---\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n",
        )
        issues = self._issues()
        self.assertTrue(any(i.code == "parse-error" and i.path == "slides/02-bullets.md" for i in issues))


if __name__ == "__main__":
    unittest.main()
