from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from deckkit.model import (
    CONTENT_TYPES,
    SLIDE_TYPES,
    SlideError,
    iter_slide_files,
    load_slides,
    load_workspace,
    parse_bullets,
    parse_chart_data,
    parse_chart_data_spec,
    parse_sections,
    parse_slide,
    parse_table,
    parse_table_with_alignment,
    table_font_size,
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

    def test_content_types_constant_is_subset(self) -> None:
        self.assertTrue(CONTENT_TYPES.issubset(SLIDE_TYPES))

    def test_table_font_falls_back_to_column_when_absent(self) -> None:
        self.assertEqual(table_font_size({"sizes": {"column": 18}}), 18)
        self.assertEqual(table_font_size({"sizes": {"column": 18, "table": 14}}), 14)


if __name__ == "__main__":
    unittest.main()
