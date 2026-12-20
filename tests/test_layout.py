from __future__ import annotations

import unittest

from deckkit.layout import (
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_table_layout,
    visual_footer_height,
    visual_footer_text,
)


class LayoutTests(unittest.TestCase):
    def test_cjk_char_is_wider_than_latin(self) -> None:
        self.assertGreater(char_units("汉"), char_units("a"))

    def test_estimate_lines_grows_with_text(self) -> None:
        short = estimate_lines("短句", 5.0, 18)
        long = estimate_lines("这是一个非常长的句子" * 10, 5.0, 18)
        self.assertEqual(short, 1)
        self.assertGreater(long, 3)

    def test_bullets_height_increases_with_items(self) -> None:
        one = estimate_bullets_height([(0, "一个要点")], 10.0, 18)
        many = estimate_bullets_height([(0, "一个要点")] * 8, 10.0, 18)
        self.assertGreater(many, one)

    def test_table_layout_grows_rows_with_wrapped_content(self) -> None:
        layout = estimate_table_layout(
            [["列一", "列二"], ["短", "长"], ["短", "这是一段会换行很多次的文字" * 4]],
            4.0,
            16,
            4.8,
        )
        self.assertEqual(len(layout.row_heights), 3)
        self.assertGreater(layout.row_heights[2], layout.row_heights[0])
        self.assertAlmostEqual(layout.total_height, sum(layout.row_heights))

    def test_visual_footer_combines_caption_and_source(self) -> None:
        self.assertEqual(visual_footer_text("", ""), "")
        self.assertEqual(visual_footer_height(""), 0.0)
        self.assertEqual(visual_footer_text("读法", "示例数据"), "读法 · 来源：示例数据")
        self.assertEqual(visual_footer_text("", "示例数据"), "来源：示例数据")
        self.assertGreater(visual_footer_height("读法"), 0.0)


if __name__ == "__main__":
    unittest.main()
