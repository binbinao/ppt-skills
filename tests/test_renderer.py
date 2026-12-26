from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from deckkit.model import load_workspace
from deckkit.renderer import build_deck
from tests.helpers import WorkspaceCase, strip_visual_theme


class RendererTests(WorkspaceCase):
    def test_builds_pptx_with_notes_table_and_chart(self) -> None:
        result = build_deck(load_workspace(self.root))
        self.assertTrue(result.path.exists())
        self.assertEqual(result.slide_count, 7)

        prs = Presentation(str(result.path))
        self.assertEqual(len(prs.slides), 7)
        notes = [slide.notes_slide.notes_text_frame.text for slide in prs.slides]
        self.assertTrue(all(text.strip() for text in notes))
        self.assertTrue(any(shape.has_chart for shape in prs.slides[4].shapes))
        self.assertTrue(any(shape.has_table for shape in prs.slides[5].shapes))

    def test_statement_title_appears_once(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: statement\ntitle: 生成很容易，判断很难。\nclaim: 判断更难\nnotes: n\n---\n补充说明。\n",
        )
        self.write_slide("03-two-column.md", "---\ntype: closing\ntitle: 结语\nnotes: n\n---\n")
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        texts = [
            shape.text_frame.text
            for shape in prs.slides[1].shapes
            if shape.has_text_frame
        ]
        joined = "\n".join(texts)
        self.assertEqual(joined.count("生成很容易，判断很难。"), 1)

    def test_image_and_quote_slides_build(self) -> None:
        assets = self.root / "assets"
        Image.new("RGB", (800, 450), (37, 99, 235)).save(assets / "cover.png")
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image\ntitle: 图片页\nclaim: 图片能正常插入\nnotes: n\nimage: assets/cover.png\ncaption: 示意图\n---\n",
        )
        self.write_slide(
            "03-two-column.md",
            "---\ntype: quote\ntitle: 引述页\nclaim: 引述能正常渲染\nnotes: n\nquote: 好的演示像一段有节奏的对话。\nattribution: 匿名\n---\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        picture = next(shape for shape in prs.slides[1].shapes if shape.shape_type == 13)
        self.assertEqual(picture._element.nvPicPr.cNvPr.get("descr"), "示意图")

    def test_image_text_and_cards_slides_build(self) -> None:
        assets = self.root / "assets"
        Image.new("RGB", (800, 450), (37, 99, 235)).save(assets / "pic.png")
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/pic.png\nalt: 流程截图\ncaption: 流程说明\nimage_side: left\nimage_ratio: 45\n---\n"
            "- 要点一\n- 要点二\n",
        )
        self.write_slide(
            "03-two-column.md",
            "---\ntype: cards\ntitle: 卡片页\nclaim: 并列维度\nnotes: n\ncolumns: 3\n---\n"
            "## 一\n短说明\n\n## 二\n- 要点一\n- 要点二\n\n## 三\n第三块说明\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        picture = next(shape for shape in prs.slides[1].shapes if shape.shape_type == 13)
        self.assertEqual(picture._element.nvPicPr.cNvPr.get("descr"), "流程截图")
        texts = [shape.text_frame.text for shape in prs.slides[1].shapes if shape.has_text_frame]
        self.assertTrue(any("要点一" in text for text in texts))
        card_texts = [shape.text_frame.text for shape in prs.slides[2].shapes if shape.has_text_frame]
        for text in ("一", "二", "三", "短说明", "要点一", "第三块说明"):
            self.assertTrue(any(text in item for item in card_texts), text)

    def test_image_side_changes_picture_position(self) -> None:
        strip_visual_theme(self.root)
        assets = self.root / "assets"
        Image.new("RGB", (800, 450), (37, 99, 235)).save(assets / "pic.png")
        base = (
            "---\ntype: image_text\ntitle: 图文页\nclaim: 图片配文\nnotes: n\n"
            "image: assets/pic.png\nalt: 图示\nimage_side: {side}\n---\n- 要点\n"
        )
        self.write_slide("02-bullets.md", base.format(side="left"))
        self.write_slide("03-two-column.md", base.format(side="right"))
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        left_pos = next(s.left for s in prs.slides[1].shapes if s.shape_type == 13)
        right_pos = next(s.left for s in prs.slides[2].shapes if s.shape_type == 13)
        self.assertLess(left_pos, right_pos)

    def test_image_explicit_alt_overrides_caption(self) -> None:
        assets = self.root / "assets"
        Image.new("RGB", (800, 450), (37, 99, 235)).save(assets / "cover.png")
        self.write_slide(
            "02-bullets.md",
            "---\ntype: image\ntitle: 图片页\nclaim: 图片有替代文本\nnotes: n\n"
            "image: assets/cover.png\ncaption: 示意图\nalt: 更清晰的替代描述\n---\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        picture = next(shape for shape in prs.slides[1].shapes if shape.shape_type == 13)
        self.assertEqual(picture._element.nvPicPr.cNvPr.get("descr"), "更清晰的替代描述")

    def test_table_alignment_caption_source_and_table_font(self) -> None:
        theme = self.root / "theme.yaml"
        theme.write_text(
            theme.read_text(encoding="utf-8").replace("table: 16", "table: 14"),
            encoding="utf-8",
        )
        self.write_slide(
            "06-table.md",
            "---\ntype: table\ntitle: 表格元数据\nclaim: 表格支持对齐与来源\n"
            "caption: 表格说明\nsource: 测试数据\nnotes: n\n---\n"
            "| 名称 | 数量 |\n| :--- | ---: |\n| 甲 | 12 |\n| 乙 | 345 |\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        table_shape = next(shape for shape in prs.slides[5].shapes if shape.has_table)
        table = table_shape.table
        self.assertEqual(table.cell(1, 0).text_frame.paragraphs[0].alignment, PP_ALIGN.LEFT)
        self.assertEqual(table.cell(1, 1).text_frame.paragraphs[0].alignment, PP_ALIGN.RIGHT)
        self.assertEqual(table.cell(1, 0).text_frame.paragraphs[0].runs[0].font.size.pt, 14)
        texts = [shape.text_frame.text for shape in prs.slides[5].shapes if shape.has_text_frame]
        self.assertIn("表格说明 · 来源：测试数据", texts)

    def test_chart_metadata_axes_and_number_format(self) -> None:
        self.write_slide(
            "05-chart.md",
            "---\ntype: chart\ntitle: 图表元数据\nclaim: 图表声明单位与来源\nchart: line\n"
            "unit: 个\nx_label: 阶段\ny_label: 问题数\nsource: 示例数据\nnotes: n\n---\n"
            "| 阶段 | 问题率 |\n| --- | --- |\n| 草稿 | 12.5% |\n| 完成 | 6% |\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        chart = next(shape.chart for shape in prs.slides[4].shapes if shape.has_chart)
        self.assertEqual(chart.category_axis.axis_title.text_frame.text, "阶段")
        self.assertEqual(chart.value_axis.axis_title.text_frame.text, "问题数（个）")
        self.assertEqual(chart.plots[0].data_labels.number_format, '0.0"%"')
        texts = [shape.text_frame.text for shape in prs.slides[4].shapes if shape.has_text_frame]
        self.assertIn("来源：示例数据", texts)

    def test_process_metrics_and_panel_two_column_build(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: process\ntitle: 流程\nclaim: 三步完成\nnotes: n\ndirection: horizontal\n---\n"
            "## 收集\n说明一\n\n## 判断\n说明二\n\n## 输出\n说明三\n",
        )
        self.write_slide(
            "03-two-column.md",
            "---\ntype: metrics\ntitle: 指标\nclaim: 两个指标\nsource: 示例数据\nnotes: n\n---\n"
            "- 42 | 指标\n- 18% | 占比 | 说明\n",
        )
        self.write_slide(
            "04-big-number.md",
            "---\ntype: two_column\ntitle: 双栏\nclaim: 比例与面板\nnotes: n\n"
            "ratio: 60:40\nvariant: panel\n---\n## 左侧\n- 要点一\n\n## 右侧\n- 要点二\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        process_texts = [shape.text_frame.text for shape in prs.slides[1].shapes if shape.has_text_frame]
        for text in ("收集", "判断", "输出", "说明一", "说明二", "说明三"):
            self.assertIn(text, process_texts)
        self.assertEqual(sum(1 for text in process_texts if text in {"1", "2", "3"}), 3)
        metrics_texts = [shape.text_frame.text for shape in prs.slides[2].shapes if shape.has_text_frame]
        for text in ("42", "指标", "18%", "占比", "说明", "来源：示例数据"):
            self.assertIn(text, metrics_texts)
        two_column_texts = [shape.text_frame.text for shape in prs.slides[3].shapes if shape.has_text_frame]
        for text in ("左侧", "右侧", "要点一", "要点二"):
            self.assertTrue(any(text in item for item in two_column_texts), text)
    def test_bold_runs_in_bullets(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: bullets\ntitle: 加粗\nclaim: 加粗词更醒目\nnotes: n\n---\n- 普通 **加粗词** 结尾\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        boxes = [shape for shape in prs.slides[1].shapes if shape.has_text_frame and "普通" in shape.text_frame.text]
        self.assertEqual(len(boxes), 1)
        runs = [(run.text, run.font.bold) for paragraph in boxes[0].text_frame.paragraphs for run in paragraph.runs]
        self.assertIn(("加粗词", True), runs)
        self.assertIn(("普通 ", False), runs)
        self.assertIn(("• ", False), runs)

    def test_bold_in_table_cells(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: table\ntitle: 表格加粗\nclaim: 数字加粗\nnotes: n\n---\n| 文件 | 作用 |\n| --- | --- |\n| BRIEF.md | **受众** 与目标 |\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        table_shape = next(shape for shape in prs.slides[1].shapes if shape.has_table)
        runs = [(run.text, run.font.bold) for run in table_shape.table.cell(1, 1).text_frame.paragraphs[0].runs]
        self.assertIn(("受众", True), runs)

    def test_hidden_slide_marked_and_unnumbered(self) -> None:
        self.write_slide(
            "08-appendix.md",
            "---\ntype: closing\ntitle: 附录\nnotes: 备答\nhidden: true\n---\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        self.assertEqual(len(prs.slides), 8)
        self.assertEqual(prs.slides[7].element.get("show"), "0")
        self.assertIsNone(prs.slides[6].element.get("show"))
        texts = [shape.text_frame.text for shape in prs.slides[7].shapes if shape.has_text_frame]
        self.assertFalse(any("/ 8" in text for text in texts))

    def test_dark_section_colors(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: section\ntitle: 暗色章节\ndark: true\nnotes: n\n---\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        slide = prs.slides[1]
        self.assertEqual(str(slide.background.fill.fore_color.rgb), "111827")
        title_shape = next(
            shape for shape in slide.shapes if shape.has_text_frame and "暗色章节" in shape.text_frame.text
        )
        self.assertEqual(title_shape.text_frame.paragraphs[0].runs[0].font.color.rgb, RGBColor(0xFF, 0xFF, 0xFF))

    def test_chart_highlight_line_points(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: chart\ntitle: 折线高亮\nclaim: B 是转折点\nnotes: n\nchart: line\nhighlight: B\n---\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 4 |\n| C | 2 |\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        chart_shape = next(shape for shape in prs.slides[1].shapes if shape.has_chart)
        series = chart_shape.chart.series[0]
        self.assertEqual(str(series.format.line.color.rgb), "4B5563")
        self.assertEqual(str(series.points[1].format.fill.fore_color.rgb), "2563EB")
        self.assertIsNone(series.points[0].format.fill.type)
        marker = series._element.get_or_add_dPt_for_point(1).get_or_add_marker()
        self.assertIn("2563EB", etree.tostring(marker).decode())

    def test_chart_highlight_points(self) -> None:
        self.write_slide(
            "02-bullets.md",
            "---\ntype: chart\ntitle: 高亮\nclaim: B 是重点\nnotes: n\nhighlight: B\n---\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 4 |\n| C | 2 |\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        chart_shape = next(shape for shape in prs.slides[1].shapes if shape.has_chart)
        series = chart_shape.chart.series[0]
        self.assertEqual(str(series.format.fill.fore_color.rgb), "4B5563")
        colors = [
            None if point.format.fill.type is None else str(point.format.fill.fore_color.rgb)
            for point in series.points
        ]
        self.assertEqual(colors, [None, "2563EB", None])

    @unittest.skipUnless(shutil.which("soffice") and shutil.which("pdftoppm"), "需要 LibreOffice 与 poppler")
    def test_preview_renders_pngs(self) -> None:
        from deckkit.preview import render_preview

        result = build_deck(load_workspace(self.root))
        pages = render_preview(result.path, dpi=60)
        self.assertEqual(len(pages), 7)
        for page in pages:
            self.assertTrue(page.exists())
            self.assertGreater(page.stat().st_size, 1000)


class PreviewEnvTests(unittest.TestCase):
    def test_darwin_injects_fontconfig_when_unset(self) -> None:
        from deckkit.preview import _libreoffice_env

        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            font_dir = work_dir / "fonts"
            font_dir.mkdir()
            with (
                patch("deckkit.preview.sys.platform", "darwin"),
                patch("deckkit.preview._existing_macos_font_dirs", return_value=[font_dir]),
                patch.dict(os.environ, {}, clear=True),
            ):
                env = _libreoffice_env(work_dir)
            config = Path(env["FONTCONFIG_FILE"])
            self.assertTrue(config.exists())
            content = config.read_text(encoding="utf-8")
            self.assertIn(f"<dir>{font_dir}</dir>", content)
            self.assertIn("fonts.dtd", content)

    def test_darwin_keeps_existing_fontconfig(self) -> None:
        from deckkit.preview import _libreoffice_env

        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            with (
                patch("deckkit.preview.sys.platform", "darwin"),
                patch.dict(os.environ, {"FONTCONFIG_FILE": "/tmp/existing.conf"}),
            ):
                env = _libreoffice_env(work_dir)
            self.assertEqual(env["FONTCONFIG_FILE"], "/tmp/existing.conf")
            self.assertFalse((work_dir / "fonts.conf").exists())

    def test_non_darwin_leaves_env_untouched(self) -> None:
        from deckkit.preview import _libreoffice_env

        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            with (
                patch("deckkit.preview.sys.platform", "linux"),
                patch.dict(os.environ, {}, clear=True),
            ):
                env = _libreoffice_env(work_dir)
            self.assertNotIn("FONTCONFIG_FILE", env)
            self.assertFalse((work_dir / "fonts.conf").exists())


if __name__ == "__main__":
    unittest.main()
