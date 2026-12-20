from __future__ import annotations

import shutil
import unittest

from PIL import Image
from pptx import Presentation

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
        self.assertTrue(any(shape.shape_type == 13 for shape in prs.slides[1].shapes))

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
