from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deckkit.model import (
    CONTENT_TYPES,
    SLIDE_TYPES,
    DeckError,
    SlideError,
    iter_slide_files,
    load_slides,
    load_workspace,
    card_columns,
    image_text_settings,
    is_bullet_body,
    parse_bullets,
    parse_chart_data,
    parse_chart_data_spec,
    parse_metrics_items,
    parse_process_steps,
    parse_inline,
    parse_sections,
    parse_slide,
    parse_table,
    parse_table_with_alignment,
    process_direction,
    table_font_size,
    two_column_settings,
)
from tests.helpers import WorkspaceCase


class ModelTests(WorkspaceCase):
    def test_template_loads(self) -> None:
        workspace = load_workspace(self.root)
        files = iter_slide_files(workspace)
        self.assertEqual(len(files), 7)
        slides = load_slides(workspace)
        self.assertEqual({slide.type for slide in slides}, {
            "title", "bullets", "two_column", "big_number", "chart", "table", "closing"
        })
        for slide in slides:
            self.assertIn(slide.type, SLIDE_TYPES)

    def test_bullets_support_nested_levels(self) -> None:
        items = parse_bullets("- 一级\n  - 二级\n- 再一级")
        self.assertEqual(items, [(0, "一级"), (1, "二级"), (0, "再一级")])

    def test_sections_split_by_h2(self) -> None:
        sections = parse_sections("## 左\n- a\n\n## 右\n- b")
        self.assertEqual(sections, [("左", "- a"), ("右", "- b")])

    def test_table_requires_separator(self) -> None:
        with self.assertRaises(ValueError):
            parse_table("| a | b |\n| 1 | 2 |")

    def test_table_alignment_parses_markdown_markers(self) -> None:
        rows, alignments = parse_table_with_alignment("| a | b | c |\n| :--- | :---: | ---: |\n| 1 | 2 | 3 |")
        self.assertEqual(rows[0], ["a", "b", "c"])
        self.assertEqual(alignments, ["left", "center", "right"])

    def test_table_separator_column_count_must_match_header(self) -> None:
        with self.assertRaises(ValueError):
            parse_table("| a | b |\n| --- |\n| 1 | 2 |")

    def test_chart_data_parses_numbers(self) -> None:
        categories, series = parse_chart_data("| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 2.5 |")
        self.assertEqual(categories, ["A", "B"])
        self.assertEqual(series, [("数值", [1.0, 2.5])])

    def test_chart_data_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            parse_chart_data("| 类别 | 数值 |\n| --- | --- |\n| A | 很多 |")

    def test_chart_spec_retains_decimals_and_percent(self) -> None:
        spec = parse_chart_data_spec(
            "| 类别 | 数量 | 占比 |\n| --- | --- | --- |\n| A | 1.50 | 18% |\n| B | 2 | 6.5% |"
        )
        self.assertEqual(spec.categories, ["A", "B"])
        self.assertEqual(spec.series, [("数量", [1.5, 2.0]), ("占比", [18.0, 6.5])])
        self.assertTrue(spec.percent)
        self.assertEqual(spec.decimals, 2)

    def test_missing_frontmatter_raises(self) -> None:
        path = self.write_slide("broken.md", "type: bullets\n")
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_unknown_type_raises(self) -> None:
        path = self.write_slide(
            "broken.md",
            "---\ntype: poster\ntitle: 海报\nnotes: n\n---\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_two_column_needs_two_sections(self) -> None:
        path = self.write_slide(
            "broken.md",
            "---\ntype: two_column\ntitle: 两栏\nclaim: c\nnotes: n\n---\n## 只有一栏\n- a\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_image_requires_path(self) -> None:
        path = self.write_slide(
            "broken.md",
            "---\ntype: image\ntitle: 图\nclaim: c\nnotes: n\n---\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_image_text_defaults_and_settings(self) -> None:
        path = self.write_slide(
            "image-text.md",
            "---\ntype: image_text\ntitle: 图文\nclaim: c\nnotes: n\nimage: assets/a.png\n---\n- 要点\n",
        )
        slide = parse_slide(path, 0)
        self.assertEqual(image_text_settings(slide), ("left", 45.0))

    def test_image_text_rejects_invalid_side_ratio_and_empty_body(self) -> None:
        base = "---\ntype: image_text\ntitle: 图文\nclaim: c\nnotes: n\nimage: assets/a.png\n{extra}---\n{body}"
        for extra, body in (
            ("image_side: up\n", "- 要点\n"),
            ("image_ratio: 70\n", "- 要点\n"),
            ("", ""),
        ):
            path = self.write_slide("broken.md", base.format(extra=extra, body=body))
            with self.assertRaises(SlideError):
                parse_slide(path, 0)

    def test_cards_defaults_columns_and_validation(self) -> None:
        path = self.write_slide(
            "cards.md",
            "---\ntype: cards\ntitle: 卡片\nclaim: c\nnotes: n\ncolumns: 2\n---\n"
            "## 一\n短说明\n\n## 二\n- 要点\n",
        )
        slide = parse_slide(path, 0)
        self.assertEqual(card_columns(slide), 2)
        self.assertFalse(is_bullet_body("短说明"))
        self.assertTrue(is_bullet_body("- 要点\n- 要点"))
        invalid = self.write_slide(
            "broken.md",
            "---\ntype: cards\ntitle: 卡片\nclaim: c\nnotes: n\ncolumns: 5\n---\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(invalid, 0)

    def test_process_and_metrics_parse(self) -> None:
        process = self.write_slide(
            "process.md",
            "---\ntype: process\ntitle: 流程\nclaim: c\nnotes: n\ndirection: vertical\n---\n"
            "## 一\n说明一\n\n## 二\n说明二\n",
        )
        slide = parse_slide(process, 0)
        self.assertEqual(process_direction(slide), "vertical")
        self.assertEqual(parse_process_steps(slide.body), [("一", "说明一"), ("二", "说明二")])
        metrics = self.write_slide(
            "metrics.md",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\n---\n"
            "- 42 | 指标\n- 18% | 占比 | 说明\n  续行\n",
        )
        slide = parse_slide(metrics, 0)
        self.assertEqual(
            parse_metrics_items(slide.body),
            [("42", "指标", ""), ("18%", "占比", "说明\n续行")],
        )

    def test_process_and_metrics_reject_invalid_values(self) -> None:
        invalid_slides = (
            "---\ntype: process\ntitle: 流程\nclaim: c\nnotes: n\ndirection: up\n---\n## 一\n说明\n",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\n---\n- 42\n",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\n---\n- 42 | 指标 | 说明 | 多余\n",
            "---\ntype: metrics\ntitle: 指标\nclaim: c\nnotes: n\n---\n孤立续行\n- 42 | 指标\n",
        )
        for content in invalid_slides:
            path = self.write_slide("broken.md", content)
            with self.assertRaises(SlideError):
                parse_slide(path, 0)

    def test_two_column_settings_and_validation(self) -> None:
        path = self.write_slide(
            "two-column.md",
            "---\ntype: two_column\ntitle: 两栏\nclaim: c\nnotes: n\n"
            "ratio: 60:40\nvariant: panel\n---\n## 左\n- a\n\n## 右\n- b\n",
        )
        slide = parse_slide(path, 0)
        self.assertEqual(two_column_settings(slide), (60.0, "panel"))
        for extra in ("ratio: 20:80\n", "ratio: 60:30\n", "ratio: 60:40:0\n", "variant: card\n"):
            path = self.write_slide(
                "broken.md",
                "---\ntype: two_column\ntitle: 两栏\nclaim: c\nnotes: n\n"
                + extra
                + "---\n## 左\n- a\n\n## 右\n- b\n",
            )
            with self.assertRaises(SlideError):
                parse_slide(path, 0)

    def test_content_types_constant_is_subset(self) -> None:
        self.assertTrue(CONTENT_TYPES.issubset(SLIDE_TYPES))

    def test_table_font_falls_back_to_column_when_absent(self) -> None:
        self.assertEqual(table_font_size({"sizes": {"column": 18}}), 18)
        self.assertEqual(table_font_size({"sizes": {"column": 18, "table": 14}}), 14)

    def test_legacy_theme_disables_rhythm_defaults_but_allows_overrides(self) -> None:
        theme_path = self.root / "theme.yaml"
        text = theme_path.read_text(encoding="utf-8")
        theme_path.write_text(text.split("\nvisual:\n", 1)[0] + "\n", encoding="utf-8")
        workspace = load_workspace(self.root)
        self.assertIsNone(workspace.config.max_low_density_ratio)
        self.assertIsNone(workspace.config.max_consecutive_text_pages)
        self.assertIsNone(workspace.config.min_visual_page_ratio)
        self.assertIsNone(workspace.config.min_bullet_chars)
        self.assertIsNone(workspace.config.min_content_fill_ratio)
        config_path = self.root / "deck.yaml"
        config_path.write_text(
            config_path.read_text(encoding="utf-8").rstrip()
            + "\nchecks:\n  max_low_density_ratio: 0.25\n",
            encoding="utf-8",
        )
        workspace = load_workspace(self.root)
        self.assertEqual(workspace.config.max_low_density_ratio, 0.25)
        self.assertIsNone(workspace.config.max_consecutive_text_pages)

    def test_rhythm_check_config_defaults_overrides_and_validation(self) -> None:
        workspace = load_workspace(self.root)
        self.assertEqual(workspace.config.max_low_density_ratio, 0.15)
        self.assertEqual(workspace.config.max_consecutive_text_pages, 2)
        self.assertEqual(workspace.config.min_visual_page_ratio, 0.4)
        self.assertEqual(workspace.config.min_bullet_chars, 12.0)
        config = self.root / "deck.yaml"
        original = config.read_text(encoding="utf-8")
        config.write_text(
            original.rstrip()
            + "\nchecks:\n  max_low_density_ratio: 0.25\n  max_consecutive_text_pages: 3\n"
            "  min_visual_page_ratio: 0.5\n  min_bullet_chars: 15.5\n",
            encoding="utf-8",
        )
        workspace = load_workspace(self.root)
        self.assertEqual(workspace.config.max_low_density_ratio, 0.25)
        self.assertEqual(workspace.config.max_consecutive_text_pages, 3)
        self.assertEqual(workspace.config.min_visual_page_ratio, 0.5)
        self.assertEqual(workspace.config.min_bullet_chars, 15.5)
        config.write_text(
            original.rstrip()
            + "\nchecks:\n  max_low_density_ratio: null\n  max_consecutive_text_pages: false\n"
            "  min_visual_page_ratio: null\n  min_bullet_chars: false\n",
            encoding="utf-8",
        )
        workspace = load_workspace(self.root)
        self.assertIsNone(workspace.config.max_low_density_ratio)
        self.assertIsNone(workspace.config.max_consecutive_text_pages)
        self.assertIsNone(workspace.config.min_visual_page_ratio)
        self.assertIsNone(workspace.config.min_bullet_chars)
        for extra in (
            "max_low_density_ratio: 1.5\n",
            "max_low_density_ratio: -0.1\n",
            "max_low_density_ratio: 很多\n",
            "max_consecutive_text_pages: 2.5\n",
            "max_consecutive_text_pages: 0\n",
            "min_visual_page_ratio: 2\n",
            "min_bullet_chars: 0\n",
            "min_bullet_chars: 很多\n",
        ):
            config.write_text(original.rstrip() + "\nchecks:\n  " + extra, encoding="utf-8")
            with self.assertRaises(DeckError):
                load_workspace(self.root)
    def test_parse_inline_bold(self) -> None:
        self.assertEqual(parse_inline("前 **加粗** 后"), [("前 ", False), ("加粗", True), (" 后", False)])

    def test_parse_inline_unpaired_asterisks_stay_literal(self) -> None:
        self.assertEqual(parse_inline("只有 ** 一半"), [("只有 ** 一半", False)])

    def test_parse_inline_adjacent_bold(self) -> None:
        self.assertEqual(parse_inline("**a**b**c**"), [("a", True), ("b", False), ("c", True)])

    def test_hidden_slide_parses(self) -> None:
        path = self.write_slide(
            "02-bullets.md",
            "---\ntype: bullets\ntitle: t\nclaim: c\nnotes: n\nhidden: true\n---\n- a\n",
        )
        self.assertTrue(parse_slide(path, 0).hidden)

    def test_dark_only_allowed_on_section(self) -> None:
        path = self.write_slide(
            "02-bullets.md",
            "---\ntype: bullets\ntitle: t\nclaim: c\nnotes: n\ndark: true\n---\n- a\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_hidden_must_be_boolean(self) -> None:
        path = self.write_slide(
            "02-bullets.md",
            "---\ntype: bullets\ntitle: t\nclaim: c\nnotes: n\nhidden: 是\n---\n- a\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)

    def test_chart_highlight_must_be_category(self) -> None:
        path = self.write_slide(
            "02-bullets.md",
            "---\ntype: chart\ntitle: t\nclaim: c\nnotes: n\nhighlight: 不存在\n---\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n",
        )
        with self.assertRaises(SlideError):
            parse_slide(path, 0)


if __name__ == "__main__":
    unittest.main()
