from __future__ import annotations

import unittest

from deckkit.layout import (
    ANNOTATE_BADGE_D,
    ANNOTATE_TEXT_GAP,
    METRICS_BLOCK_GAP,
    METRICS_GAP,
    METRICS_PADDING,
    Geometry,
    annotate_item_height,
    annotate_layout,
    annotate_legend_tops,
    annotate_marker_top,
    card_grid_layout,
    card_row_layout,
    char_units,
    estimate_bullets_height,
    estimate_lines,
    estimate_table_layout,
    fit_metric_value_font,
    geometry_from_theme,
    metric_note_size,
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

    def test_estimate_lines_counts_explicit_breaks(self) -> None:
        self.assertEqual(estimate_lines("第一行\n第二行\n第三行", 8.0, 16), 3)
        self.assertEqual(
            estimate_lines("一行\n" + "很长的句子" * 8, 3.0, 16),
            1 + estimate_lines("很长的句子" * 8, 3.0, 16),
        )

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

    def test_table_layout_content_aware_column_widths(self) -> None:
        rows = [
            ["维度", "中等长度列", "最长的一列，包含很多需要换行的说明文字与细节"],
            ["短", "另一段中等长度文字", "更长的一段内容用于验证自动列宽分配"],
        ]
        equal = estimate_table_layout(rows, 9.0, 16, 4.0)
        aware = estimate_table_layout(rows, 9.0, 16, 4.0, content_aware=True)
        self.assertEqual(len({round(width, 4) for width in equal.col_widths}), 1)
        self.assertLess(aware.col_widths[0], aware.col_widths[1])
        self.assertLess(aware.col_widths[1], aware.col_widths[2])
        self.assertAlmostEqual(sum(aware.col_widths), 9.0)
        self.assertTrue(all(width >= 9.0 * 0.18 - 1e-6 for width in aware.col_widths))

    def test_table_layout_content_aware_redistributes_row_heights(self) -> None:
        rows = [
            ["范围", "说明"],
            ["一行", "单行内容"],
            ["三行", "第一行\n第二行\n第三行"],
            ["一行", "单行内容"],
        ]
        aware = estimate_table_layout(rows, 9.0, 16, 4.0, content_aware=True)
        self.assertAlmostEqual(aware.total_height, 3.6)
        self.assertGreater(aware.row_heights[2], aware.row_heights[1])
        self.assertGreater(aware.row_heights[2], aware.row_heights[0])

    def test_table_layout_content_aware_reserves_wrap_safety(self) -> None:
        rows = [["标题"], ["一二三四五六七八"]]
        layout = estimate_table_layout(rows, 2.0, 16, 1.1, content_aware=True)
        self.assertGreater(layout.row_heights[1], 0.55)

    def test_card_row_layout_stacks_full_width_rows(self) -> None:
        geometry = geometry_from_theme({})
        layout = card_row_layout(geometry, 4, footer_h=0.352)
        self.assertEqual(layout.rows, 4)
        self.assertAlmostEqual(layout.card_w, geometry.content_w)
        self.assertAlmostEqual(
            layout.top(geometry, 3) + layout.card_h,
            geometry.content_top + geometry.content_h - 0.352,
        )
        self.assertGreater(layout.body_w, layout.heading_w)

    def test_metrics_layout_follows_label_and_promotes_note_size(self) -> None:
        geometry = geometry_from_theme({})
        layout = metrics_layout(geometry, 3, follow_label=True)
        self.assertAlmostEqual(
            layout.note_top, layout.label_top + layout.label_h + METRICS_BLOCK_GAP
        )
        self.assertAlmostEqual(layout.col_gap, METRICS_GAP)
        self.assertAlmostEqual(layout.padding, METRICS_PADDING)
        self.assertGreater(layout.note_h, 1.2)
        self.assertEqual(metric_note_size({"small": 12, "column": 16}, True), 16.0)
        self.assertEqual(metric_note_size({"small": 12, "column": 16}, False), 12.0)

    def test_annotate_legend_tops_follow_markers_and_avoid_overlap(self) -> None:
        self.assertGreaterEqual(ANNOTATE_TEXT_GAP, ANNOTATE_BADGE_D + 0.12)
        marker_top = annotate_marker_top(2.0, 18.0, ANNOTATE_BADGE_D)
        self.assertAlmostEqual(
            marker_top + ANNOTATE_BADGE_D / 2,
            2.0 + 18.0 * 1.03 / 72.0,
        )
        layout = annotate_layout(geometry_from_theme({}), 0.0)
        self.assertGreaterEqual(layout.text_width, 4.1)
        texts = ["短说明", "短说明", "短说明"]
        tops = annotate_legend_tops(
            [0.12, 0.58, 0.94],
            texts,
            4.0,
            18,
            placement_top=1.0,
            placement_height=4.0,
            content_top=0.5,
            available_h=5.0,
            item_gap=0.2,
        )
        heights = [annotate_item_height(text, 4.0, 18) for text in texts]
        for y, top, height in zip([0.12, 0.58, 0.94], tops, heights):
            self.assertAlmostEqual(top + height / 2, 1.0 + y * 4.0, delta=0.25)
        close = annotate_legend_tops(
            [0.4, 0.42, 0.44],
            texts,
            2.0,
            18,
            placement_top=1.0,
            placement_height=4.0,
            content_top=0.5,
            available_h=2.0,
            item_gap=0.2,
        )
        close_heights = [annotate_item_height(text, 2.0, 18) for text in texts]
        for index in range(2):
            self.assertGreaterEqual(
                close[index + 1],
                close[index] + close_heights[index] + 0.2 - 1e-6,
            )
        self.assertGreaterEqual(close[0], 0.5 - 1e-6)
        self.assertLessEqual(close[-1] + close_heights[-1], 2.5 + 1e-6)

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
