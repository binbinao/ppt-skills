from __future__ import annotations

import unittest
from pathlib import Path

from PIL import Image
from pptx import Presentation

from deckkit.checks import check_workspace, has_errors
from deckkit.layout import image_placement
from deckkit.model import (
    load_workspace,
    parse_slide,
    SlideError,
    image_grid_columns,
    image_grid_items,
    image_annotations,
    image_fit_focus,
    image_scrim,
    image_align,
)
from deckkit.renderer import build_deck
from tests.helpers import WorkspaceCase, strip_visual_theme


def make_png(path: Path, size: tuple[int, int] = (800, 450), color=(37, 99, 235)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path)


def write_empty_credits(root: Path) -> None:
    (root / "assets" / "CREDITS.md").write_text("---\ncredit_schema: 1\nassets: []\n---\n", encoding="utf-8")


class ImageGeometryTests(unittest.TestCase):
    def test_contain_centers_image_without_crop(self) -> None:
        rect = image_placement(1.0, 2.0, 4.0, 2.0, 2, 2, fit="contain")
        self.assertAlmostEqual(rect.left, 2.0)
        self.assertAlmostEqual(rect.top, 2.0)
        self.assertAlmostEqual(rect.width, 2.0)
        self.assertAlmostEqual(rect.height, 2.0)
        self.assertEqual((rect.crop_left, rect.crop_top, rect.crop_right, rect.crop_bottom), (0, 0, 0, 0))

    def test_cover_focus_vertical_crop(self) -> None:
        center = image_placement(0, 0, 4.0, 2.0, 2, 2, fit="cover", focus="center")
        top = image_placement(0, 0, 4.0, 2.0, 2, 2, fit="cover", focus="top")
        bottom = image_placement(0, 0, 4.0, 2.0, 2, 2, fit="cover", focus="bottom")
        self.assertAlmostEqual(center.width, 4.0)
        self.assertAlmostEqual(center.height, 2.0)
        self.assertAlmostEqual(center.crop_top, 0.25)
        self.assertAlmostEqual(center.crop_bottom, 0.25)
        self.assertAlmostEqual(top.crop_top, 0.0)
        self.assertAlmostEqual(top.crop_bottom, 0.5)
        self.assertAlmostEqual(bottom.crop_top, 0.5)
        self.assertAlmostEqual(bottom.crop_bottom, 0.0)

    def test_cover_focus_horizontal_crop(self) -> None:
        center = image_placement(0, 0, 2.0, 4.0, 4, 2, fit="cover", focus="center")
        left = image_placement(0, 0, 2.0, 4.0, 4, 2, fit="cover", focus="left")
        right = image_placement(0, 0, 2.0, 4.0, 4, 2, fit="cover", focus="right")
        self.assertAlmostEqual(center.crop_left, 0.375)
        self.assertAlmostEqual(center.crop_right, 0.375)
        self.assertAlmostEqual(left.crop_left, 0.0)
        self.assertAlmostEqual(left.crop_right, 0.75)
        self.assertAlmostEqual(right.crop_left, 0.75)
        self.assertAlmostEqual(right.crop_right, 0.0)


class ImageModelTests(WorkspaceCase):
    def _slide(self, text: str):
        path = self.write_slide("02-bullets.md", text)
        return parse_slide(path, 0)

    def test_image_defaults_and_explicit_fields(self) -> None:
        slide = self._slide("---\ntype: image\ntitle: 图\nclaim: c\nnotes: n\nimage: assets/a.png\n---\n")
        self.assertEqual(image_fit_focus(slide), ("contain", "center"))
        slide = self._slide(
            "---\ntype: image\ntitle: 图\nclaim: c\nnotes: n\nimage: assets/a.png\nfit: cover\nfocus: top\nsource: 示例\n---\n"
        )
        self.assertEqual(image_fit_focus(slide), ("cover", "top"))
        self.assertEqual(slide.value("source"), "示例")

    def test_image_full_defaults_and_scrim_validation(self) -> None:
        slide = self._slide(
            "---\ntype: image_full\nclaim: 结论\nimage: assets/a.png\nnotes: n\n---\n"
        )
        self.assertEqual(image_scrim(slide), 0.65)
        self.assertEqual(image_align(slide), "left")
        self._slide("---\ntype: image_full\nclaim: 结论\nimage: assets/a.png\nnotes: n\nscrim: 0.85\nalign: center\n---\n")
        for bad in ("0.9", "-0.1", "high"):
            with self.assertRaises(SlideError):
                self._slide(f"---\ntype: image_full\nclaim: 结论\nimage: assets/a.png\nnotes: n\nscrim: {bad}\n---\n")

    def test_image_grid_defaults_and_validation(self) -> None:
        text = (
            "---\ntype: image_grid\ntitle: 网格\nclaim: c\nnotes: n\nimages:\n"
            + "".join(f"  - path: assets/{i}.png\n    caption: 图 {i}\n" for i in range(1, 5))
            + "---\n"
        )
        slide = self._slide(text)
        self.assertEqual(image_grid_columns(slide), 2)
        items = image_grid_items(slide)
        self.assertEqual(len(items), 4)
        self.assertEqual(items[0].focus, "center")
        five = text.rsplit("---\n", 1)[0] + "  - path: assets/5.png\n---\n"
        self.assertEqual(image_grid_columns(self._slide(five)), 3)
        for bad in (
            "---\ntype: image_grid\ntitle: 网格\nclaim: c\nnotes: n\nimages:\n  - path: assets/1.png\n---\n",
            "---\ntype: image_grid\ntitle: 网格\nclaim: c\nnotes: n\ncolumns: 4\nimages:\n  - path: assets/1.png\n  - path: assets/2.png\n---\n",
            "---\ntype: image_grid\ntitle: 网格\nclaim: c\nnotes: n\nimages:\n  - path: assets/1.png\n    focus: diagonal\n  - path: assets/2.png\n---\n",
        ):
            with self.assertRaises(SlideError):
                self._slide(bad)

    def test_image_annotate_defaults_and_validation(self) -> None:
        base = (
            "---\ntype: image_annotate\ntitle: 标注\nclaim: c\nnotes: n\nimage: assets/a.png\n"
            "annotations:\n  - x: 0.2\n    y: 0.3\n    text: 按钮\n  - x: 0.8\n    y: 0.7\n    text: 输入框\n---\n"
        )
        slide = self._slide(base)
        annotations = image_annotations(slide)
        self.assertEqual([item.label for item in annotations], ["1", "2"])
        self.assertEqual(image_fit_focus(slide), ("contain", "center"))
        for bad in (
            "---\ntype: image_annotate\ntitle: 标注\nclaim: c\nnotes: n\nimage: assets/a.png\nannotations: []\n---\n",
            "---\ntype: image_annotate\ntitle: 标注\nclaim: c\nnotes: n\nimage: assets/a.png\nannotations:\n  - x: 1.2\n    y: 0.3\n    text: 按钮\n---\n",
            "---\ntype: image_annotate\ntitle: 标注\nclaim: c\nnotes: n\nimage: assets/a.png\nannotations:\n  - x: 0.2\n    y: 0.3\n    text: ''\n---\n",
        ):
            with self.assertRaises(SlideError):
                self._slide(bad)


class ImageChecksTests(WorkspaceCase):
    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self):
        return {issue.code for issue in self._issues()}

    def _replace_slide(self, text: str) -> None:
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide("01-image.md", text)

    def test_theme_scrim_tokens_and_contrast(self) -> None:
        theme = (self.root / "theme.yaml").read_text(encoding="utf-8")
        self.assertIn("scrim:", theme)
        self.assertIn("on_scrim:", theme)
        (self.root / "theme.yaml").write_text(
            theme.replace('on_scrim: "#FFFFFF"', 'on_scrim: "#222222"'), encoding="utf-8"
        )
        self.assertIn("low-contrast", self._codes())

    def test_missing_credits_warns_and_existing_manifest_requires_entry(self) -> None:
        strip_visual_theme(self.root)
        make_png(self.root / "assets" / "pic.png")
        self._replace_slide(
            "---\ntype: image\ntitle: 图片\nclaim: c\nnotes: n\nimage: assets/pic.png\nalt: 图\ncaption: 说明\n---\n"
        )
        (self.root / "assets" / "CREDITS.md").unlink()
        self.assertIn("missing-credits", self._codes())
        self.assertFalse(has_errors(self._issues()))
        write_empty_credits(self.root)
        self.assertIn("missing-credit", self._codes())
        self.assertTrue(has_errors(self._issues()))

    def test_invalid_image_and_low_resolution(self) -> None:
        (self.root / "assets" / "bad.png").write_bytes(b"not-an-image")
        self._replace_slide(
            "---\ntype: image\ntitle: 图片\nclaim: c\nnotes: n\nimage: assets/bad.png\nalt: 图\ncaption: 说明\n---\n"
        )
        write_empty_credits(self.root)
        self.assertIn("invalid-image", self._codes())
        make_png(self.root / "assets" / "small.png", (120, 80))
        self._replace_slide(
            "---\ntype: image\ntitle: 图片\nclaim: c\nnotes: n\nimage: assets/small.png\nalt: 图\ncaption: 说明\n---\n"
        )
        self.assertIn("low-resolution-image", self._codes())

    def test_low_resolution_uses_rendered_width_for_portrait_contain(self) -> None:
        write_empty_credits(self.root)
        make_png(self.root / "assets" / "portrait.png", (1200, 4000))
        self._replace_slide(
            "---\ntype: image\ntitle: 图片\nclaim: c\nnotes: n\n"
            "image: assets/portrait.png\nalt: 图\ncaption: 说明\n---\n"
        )
        issues = self._issues()
        self.assertNotIn("low-resolution-image", {issue.code for issue in issues})

    def test_image_full_grid_annotate_checks(self) -> None:
        make_png(self.root / "assets" / "a.png")
        write_empty_credits(self.root)
        self._replace_slide(
            "---\ntype: image_full\nclaim: 全幅结论\nimage: assets/a.png\nnotes: n\n---\n"
        )
        codes = self._codes()
        self.assertIn("missing-alt", codes)
        self.assertIn("missing-caption", codes)

        self._replace_slide(
            "---\ntype: image_grid\ntitle: 网格\nclaim: 并列\nnotes: n\nimages:\n"
            "  - path: assets/a.png\n    caption: 很长很长的图注" + "很" * 40 + "\n"
            "  - path: assets/a.png\n---\n"
        )
        codes = self._codes()
        self.assertIn("missing-alt", codes)
        self.assertIn("text-overflow", codes)

        self._replace_slide(
            "---\ntype: image_annotate\ntitle: 标注\nclaim: 结构\nnotes: n\nimage: assets/a.png\n"
            "alt: 截图\ncaption: 标注说明\nannotations:\n"
            + "".join(f"  - x: 0.2\n    y: 0.2\n    text: {'这是一条很长的标注文字' * 3}\n" for _ in range(5))
            + "---\n"
        )
        self.assertIn("text-overflow", self._codes())


class ImageRendererTests(WorkspaceCase):
    def _build(self) -> Presentation:
        result = build_deck(load_workspace(self.root))
        return Presentation(str(result.path))

    def test_image_full_builds_scrim_on_scrim_text_and_alt(self) -> None:
        strip_visual_theme(self.root)
        make_png(self.root / "assets" / "wide.png", (1600, 900))
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide(
            "01-full.md",
            "---\ntype: image_full\ntitle: 全幅标题\nclaim: 一句话结论\nimage: assets/wide.png\n"
            "alt: 全幅替代文本\ncaption: 图注\nsource: 示例\nnotes: n\n---\n",
        )
        prs = self._build()
        shapes = list(prs.slides[0].shapes)
        pictures = [s for s in shapes if s.shape_type == 13]
        self.assertEqual(len(pictures), 1)
        self.assertEqual(pictures[0]._element.nvPicPr.cNvPr.get("descr"), "全幅替代文本")
        self.assertAlmostEqual(pictures[0].left, 0)
        self.assertAlmostEqual(pictures[0].top, 0)
        texts = "\n".join(s.text_frame.text for s in shapes if s.has_text_frame)
        for expected in ("全幅标题", "一句话结论", "图注", "来源：示例"):
            self.assertIn(expected, texts)
        scrim = next(s for s in shapes if s.shape_type == 1)
        self.assertAlmostEqual(scrim.width, prs.slide_width)

    def test_image_grid_and_annotate_build(self) -> None:
        make_png(self.root / "assets" / "a.png")
        make_png(self.root / "assets" / "b.png")
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide(
            "01-grid.md",
            "---\ntype: image_grid\ntitle: 网格页\nclaim: 并列对比\nnotes: n\ncolumns: 3\nimages:\n"
            "  - path: assets/a.png\n    caption: 甲\n    alt: 甲图\n"
            "  - path: assets/b.png\n    caption: 乙\n    focus: top\n"
            "  - path: assets/a.png\n    caption: 丙\n"
            "  - path: assets/b.png\n    caption: 丁\n"
            "  - path: assets/a.png\n    caption: 戊\n"
            "---\n",
        )
        self.write_slide(
            "02-annotate.md",
            "---\ntype: image_annotate\ntitle: 标注页\nclaim: 关键区域\nnotes: n\nimage: assets/a.png\n"
            "alt: 界面截图\ncaption: 界面说明\nsource: 示例\nannotations:\n"
            "  - x: 0.25\n    y: 0.3\n    text: 按钮\n  - x: 0.75\n    y: 0.7\n    text: 输入框\n    label: A\n---\n",
        )
        prs = self._build()
        grid = list(prs.slides[0].shapes)
        self.assertEqual(len([s for s in grid if s.shape_type == 13]), 5)
        grid_text = "\n".join(s.text_frame.text for s in grid if s.has_text_frame)
        for expected in ("网格页", "并列对比", "甲", "戊"):
            self.assertIn(expected, grid_text)
        annotate = list(prs.slides[1].shapes)
        self.assertEqual(len([s for s in annotate if s.shape_type == 13]), 1)
        annotate_text = "\n".join(s.text_frame.text for s in annotate if s.has_text_frame)
        for expected in ("标注页", "关键区域", "1", "2", "A", "按钮", "输入框", "界面说明", "来源：示例"):
            self.assertIn(expected, annotate_text)

    def test_cover_focus_and_image_text_source(self) -> None:
        strip_visual_theme(self.root)
        make_png(self.root / "assets" / "a.png", (1600, 400))
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide(
            "01-image.md",
            "---\ntype: image\ntitle: 封面\nclaim: c\nnotes: n\nimage: assets/a.png\n"
            "fit: cover\nfocus: left\ncaption: 图注\nsource: 示例\nalt: 图\n---\n",
        )
        self.write_slide(
            "02-text.md",
            "---\ntype: image_text\ntitle: 图文\nclaim: c\nnotes: n\nimage: assets/a.png\n"
            "fit: cover\nfocus: right\ncaption: 图注\nsource: 示例\nalt: 图\n---\n- 要点\n",
        )
        prs = self._build()
        first = next(s for s in prs.slides[0].shapes if s.shape_type == 13)
        self.assertAlmostEqual(first.crop_left, 0.0)
        self.assertGreater(first.crop_right, 0.0)
        second = next(s for s in prs.slides[1].shapes if s.shape_type == 13)
        self.assertGreater(second.crop_left, 0.0)
        self.assertAlmostEqual(second.crop_right, 0.0)
        texts = "\n".join(s.text_frame.text for s in prs.slides[0].shapes if s.has_text_frame)
        self.assertIn("图注 · 来源：示例", texts)


if __name__ == "__main__":
    unittest.main()
