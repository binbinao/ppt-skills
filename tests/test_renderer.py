from __future__ import annotations

import shutil
import unittest

from PIL import Image
from pptx import Presentation
from pptx.enum.text import PP_ALIGN

from deckkit.model import load_workspace
from deckkit.renderer import build_deck
from tests.helpers import WorkspaceCase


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

    @unittest.skipUnless(shutil.which("soffice") and shutil.which("pdftoppm"), "需要 LibreOffice 与 poppler")
    def test_preview_renders_pngs(self) -> None:
        from deckkit.preview import render_preview

        result = build_deck(load_workspace(self.root))
        pages = render_preview(result.path, dpi=60)
        self.assertEqual(len(pages), 7)
        for page in pages:
            self.assertTrue(page.exists())
            self.assertGreater(page.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
