from __future__ import annotations

import unittest

from deckkit.layout import (
    Geometry,
    card_grid_layout,
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_table_layout,
    fit_metric_value_font,
    geometry_from_theme,
    metrics_layout,
    process_layout,
    split_layout,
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

    def test_geometry_uses_defaults_and_layout_tokens(self) -> None:
        default = geometry_from_theme({})
        self.assertAlmostEqual(default.margin_x, 0.7)
        self.assertAlmostEqual(default.gap, 0.5)
        self.assertAlmostEqual(default.card_gap, 0.35)
        self.assertAlmostEqual(default.card_padding, 0.3)
        self.assertAlmostEqual(default.card_radius, 0.12)
        custom = geometry_from_theme(
            {
                "slide_size": {"width": 16.0, "height": 9.0},
                "layout": {
                    "margin_x": 1.0,
                    "gap": 0.8,
                    "card_gap": 0.2,
                    "card_padding": 0.4,
                    "card_radius": 0.2,
                },
            }
        )
        self.assertAlmostEqual(custom.content_w, 14.0)
        self.assertAlmostEqual(custom.column_w, (14.0 - 0.8) / 2)
        self.assertAlmostEqual(custom.card_radius, 0.2)

    def test_split_layout_reserves_gap_and_sums_to_content(self) -> None:
        geometry = Geometry(13.333, 7.5)
        split = split_layout(geometry, 45)
        self.assertAlmostEqual(split.first_x, geometry.margin_x)
        self.assertAlmostEqual(split.first_w + split.second_w + geometry.gap, geometry.content_w)
        self.assertAlmostEqual(split.second_x, split.first_x + split.first_w + geometry.gap)

    def test_card_grid_layout_uses_card_gap_and_padding(self) -> None:
        geometry = Geometry(13.333, 7.5)
        layout = card_grid_layout(geometry, 3)
        expected_w = (geometry.content_w - 2 * geometry.card_gap) / 3
        self.assertAlmostEqual(layout.card_w, expected_w)
        self.assertAlmostEqual(layout.inner_w, expected_w - 2 * geometry.card_padding)
        self.assertAlmostEqual(layout.left(geometry, 1), geometry.margin_x + expected_w + geometry.card_gap)


    def test_card_grid_layout_reserves_footer_height(self) -> None:
        geometry = Geometry(13.333, 7.5)
        footer_h = visual_footer_height("卡片对照", width=geometry.content_w)
        layout = card_grid_layout(geometry, 3, footer_h=footer_h)
        self.assertAlmostEqual(layout.card_h, geometry.content_h - footer_h)
        self.assertAlmostEqual(layout.inner_h, layout.card_h - 2 * geometry.card_padding)
        clamped = card_grid_layout(geometry, 3, footer_h=geometry.content_h + 5)
        self.assertEqual(clamped.card_h, 0.5)

    def test_process_layout_divides_nodes_and_rows(self) -> None:
        geometry = Geometry(13.333, 7.5)
        horizontal = process_layout(geometry, 4, "horizontal")
        self.assertEqual(horizontal.count, 4)
        self.assertAlmostEqual(horizontal.node_w, geometry.content_w / 4)
        self.assertLess(horizontal.text_w, horizontal.node_w)
        vertical = process_layout(geometry, 4, "vertical")
        self.assertAlmostEqual(vertical.available_h, geometry.content_h / 4)
        self.assertLess(vertical.text_w, geometry.content_w)

    def test_metrics_layout_and_value_font_fit(self) -> None:
        geometry = Geometry(13.333, 7.5)
        footer_h = visual_footer_height("来源：示例数据")
        layout = metrics_layout(geometry, 3, footer_h)
        expected_w = (geometry.content_w - 2 * geometry.card_gap) / 3
        self.assertEqual(layout.columns, 3)
        self.assertAlmostEqual(layout.col_w, expected_w)
        self.assertAlmostEqual(layout.inner_w, expected_w - layout.bar_w - 2 * geometry.card_padding)
        self.assertAlmostEqual(layout.left(geometry, 1), geometry.margin_x + expected_w + geometry.card_gap)
        self.assertLess(layout.block_h, geometry.content_h)
        size, overflow = fit_metric_value_font("42", layout.inner_w, 44.0, 12.0)
        self.assertEqual(size, 44.0)
        self.assertFalse(overflow)
        size, overflow = fit_metric_value_font("123456789012345678901234567890", 1.0, 44.0, 12.0)
        self.assertEqual(size, 12.0)
        self.assertTrue(overflow)


if __name__ == "__main__":
    unittest.main()
