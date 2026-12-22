from __future__ import annotations

import unittest
from pathlib import Path

import yaml
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE

from deckkit.checks import check_workspace, has_errors
from deckkit.layout import full_bleed_footer_top, full_bleed_layout, geometry_from_theme
from deckkit.model import load_workspace
from deckkit.renderer import build_deck
from deckkit.visual import (
    grid_columns_for_density,
    image_text_ratio,
    is_visual_v1,
    slide_geometry,
    two_column_ratio,
    validate_visual_theme,
)
from tests.helpers import WorkspaceCase


class VisualV1Case(WorkspaceCase):
    def setUp(self) -> None:
        super().setUp()
        self._clear_slides()

    def _theme(self):
        return yaml.safe_load((self.root / "theme.yaml").read_text(encoding="utf-8"))

    def _write_theme(self, theme) -> None:
        (self.root / "theme.yaml").write_text(
            yaml.safe_dump(theme, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    def _clear_slides(self) -> None:
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()

    def _image(self, name: str, color=(20, 30, 40), size=(640, 360)) -> str:
        path = self.root / "assets" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, color).save(path)
        rel = f"assets/{name}"
        credits_path = self.root / "assets" / "CREDITS.md"
        text = credits_path.read_text(encoding="utf-8") if credits_path.exists() else "---\ncredit_schema: 1\nassets: []\n---\n"
        match = text.split("---", 2)
        data = yaml.safe_load(match[1])
        assets = data.setdefault("assets", [])
        if not any(entry.get("asset") == rel for entry in assets):
            assets.append(
                {
                    "asset": rel,
                    "kind": "manual",
                    "title": name,
                    "creator": "测试",
                    "license": "测试",
                    "details": "测试素材",
                    "accessed": "2026-01-01",
                }
            )
        credits_path.write_text(
            "---\n" + yaml.safe_dump(data, allow_unicode=True, sort_keys=False) + "---\n",
            encoding="utf-8",
        )
        return rel

    def _manifest(self, entries: dict[str, str]) -> None:
        path = self.root / "assets" / "manifest.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {key: {"style": value} for key, value in entries.items()}
        path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")

    def _write(self, name: str, text: str) -> None:
        (self.root / "slides" / name).write_text(text, encoding="utf-8")

    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self):
        return [issue.code for issue in self._issues()]

    def _image_slide_text(self, kind: str, extra: str = "") -> str:
        return (
            "---\n"
            f"type: {kind}\n"
            "title: 图片页\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "image_role: evidence\n"
            "claim: 图片支撑这一页的主张\n"
            "notes: n\n"
            "image: assets/pic.png\n"
            "alt: 替代文本\n"
            "caption: 图片说明\n"
            "source: 示例机构发布\n"
            f"{extra}"
            "---\n\n"
        )

    def _grid_slide(self, items: list[str], *, slide_source: str | None = "示例机构发布") -> str:
        lines = [
            "---",
            "type: image_grid",
            "title: 网格",
            "composition_role: editorial",
            "rhythm_role: steady",
            "image_role: gallery",
            "claim: 五张图说明同一个趋势",
            "notes: n",
        ]
        if slide_source is not None:
            lines.append(f"source: {slide_source}")
        lines.append("images:")
        lines.extend(items)
        lines.extend(["---", ""])
        return "\n".join(lines)
    def _bullets(self, name: str, role: str = "editorial", rhythm: str = "steady") -> None:
        self._write(
            name,
            "---\n"
            "type: bullets\n"
            "title: 关键判断\n"
            f"composition_role: {role}\n"
            f"rhythm_role: {rhythm}\n"
            "claim: 这一页要让听众记住一个判断\n"
            "notes: n\n"
            "---\n\n"
            "- 这是一条足够长的要点内容\n",
        )

    def _image_slide(self, name: str, kind: str, extra: str = "", image: str = "assets/pic.png") -> None:
        self._write(
            name,
            "---\n"
            f"type: {kind}\n"
            "title: 图片页\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "image_role: evidence\n"
            "claim: 图片支撑这一页的主张\n"
            "notes: n\n"
            f"image: {image}\n"
            "alt: 替代文本\n"
            "caption: 图片说明\n"
            "source: 示例机构发布\n"
            f"{extra}"
            "---\n\n",
        )


class VisualSchemaTests(VisualV1Case):
    def test_v1_switch_and_theme_validation(self) -> None:
        self.assertTrue(is_visual_v1({"visual": None}))
        self.assertFalse(is_visual_v1({}))
        problems = validate_visual_theme({"visual": None})
        self.assertTrue(problems)

        theme = self._theme()
        theme["visual"]["unexpected"] = 1
        theme["visual"]["image_roles"]["bad"] = {
            "fit": "cover",
            "styles": ["screenshot"],
            "frame": "none",
            "overlay": {"mode": "scrim", "opacity": 0.5},
        }
        theme["visual"]["image_roles"]["extra_opacity"] = {
            "fit": "contain",
            "styles": ["photo"],
            "frame": "none",
            "overlay": {"mode": "none", "opacity": 0.1},
        }
        theme["visual"]["composition_roles"]["bad"] = {
            "weight": "quiet",
            "density": "standard",
            "focal_side": "middle",
            "split_bias": "balanced",
            "surface": "plain",
            "flow": "horizontal",
        }
        theme["visual"]["rhythm_rules"]["min_image_page_ratio"] = 0.9
        problems = validate_visual_theme(theme)
        messages = "\n".join(problem.message for problem in problems)
        self.assertIn("未知字段", messages)
        self.assertIn("只能 contain", messages)
        self.assertIn("mode=none", messages)
        self.assertIn("focal_side", messages)
        self.assertIn("不能大于", messages)

        self._bullets("01-bullets.md")
        self._write_theme({"visual": None})
        self.assertIn("theme visual 必须是 mapping", "\n".join(issue.message for issue in self._issues()))

    def test_missing_roles_and_forbidden_legacy_fields(self) -> None:
        self._image("pic.png")
        self._manifest({"assets/pic.png": "photo"})
        self._write("01-image.md", self._image_slide_text("image").replace("composition_role: editorial\n", ""))
        missing = [issue for issue in self._issues() if issue.code == "missing-role"]
        self.assertTrue(missing)

        self._image_slide("01-image.md", "image", "image_side: right\nimage_ratio: 45\n")
        issues = self._issues()
        self.assertTrue(any(issue.code == "forbidden-slide-field" for issue in issues))
        self.assertFalse(has_errors([issue for issue in issues if issue.code not in {"forbidden-slide-field", "missing-role"}]))
        self._write("01-image.md", self._image_slide_text("image"))
        self._manifest({"assets/pic.png": "photo"})
        self.assertFalse(has_errors(self._issues()))

    def test_composition_mapping_helpers(self) -> None:
        theme = self._theme()
        composition = theme["visual"]["composition_roles"]
        self.assertEqual(image_text_ratio({"split_bias": "focal"}), 55)
        self.assertEqual(image_text_ratio({"split_bias": "balanced"}), 45)
        self.assertEqual(image_text_ratio({"split_bias": "supporting"}), 35)
        self.assertEqual(two_column_ratio({"focal_side": "left", "split_bias": "focal"})[0], 65)
        self.assertEqual(two_column_ratio({"focal_side": "right", "split_bias": "supporting"})[0], 65)
        self.assertEqual(two_column_ratio({"focal_side": "center", "split_bias": "balanced"})[0], 50)
        ratio, error = two_column_ratio({"focal_side": "center", "split_bias": "focal"})
        self.assertIsNone(ratio)
        self.assertIsNotNone(error)

        self.assertEqual(grid_columns_for_density({"density": "compact"}, 2), 2)
        self.assertEqual(grid_columns_for_density({"density": "compact"}, 3), 3)
        self.assertEqual(grid_columns_for_density({"density": "standard"}, 4), 2)
        self.assertEqual(grid_columns_for_density({"density": "standard"}, 5), 3)
        self.assertEqual(grid_columns_for_density({"density": "spacious"}, 6), 2)

        sizes = theme["sizes"]
        base = geometry_from_theme(theme)
        compact = slide_geometry(base, "bullets", composition["evidence"], sizes)
        spacious = slide_geometry(base, "bullets", composition["impact"], sizes)
        self.assertLess(compact.gap, base.gap)
        self.assertGreater(spacious.gap, base.gap)
        self.assertGreater(compact.claim_h, 0)
        grid = slide_geometry(base, "image_grid", composition["editorial"], sizes)
        self.assertGreater(grid.claim_h, 0)
        annotate = slide_geometry(base, "image_annotate", composition["editorial"], sizes)
        self.assertGreater(annotate.claim_h, 0)


class VisualContentTests(VisualV1Case):
    def test_manifest_and_source_contract(self) -> None:
        self._image_slide("01-image.md", "image", image=self._image("pic.png"))
        codes = self._codes()
        self.assertIn("missing-manifest", codes)

        self._manifest({"assets/pic.png": "screenshot"})
        self.assertNotIn("style-not-allowed", self._codes())

        self._manifest({"assets/pic.png": "screenshot", "assets/unused.png": "photo"})
        self.assertIn("unknown-manifest-key", self._codes())

        self._write("01-image.md", self._image_slide_text("image").replace("示例机构发布", "见 assets/CREDITS.md"))
        self.assertIn("invalid-source", self._codes())
        self._write("01-image.md", self._image_slide_text("image").replace("示例机构发布", "/Users/me/photo.jpg"))
        self.assertIn("invalid-source", self._codes())
        self._write("01-image.md", self._image_slide_text("image").replace("示例机构发布", "https://example.com/assets/photo.jpg"))
        self.assertNotIn("invalid-source", self._codes())
        self._write("01-image.md", self._image_slide_text("image").replace("示例机构发布", "DOE / NREL"))
        self.assertNotIn("invalid-source", self._codes())

        self._manifest({"assets/pic.png": "photo"})
        self._write("01-image.md", self._image_slide_text("image").replace("image_role: evidence", "image_role: feature"))
        self.assertNotIn("style-not-allowed", self._codes())
        self._manifest({"assets/pic.png": "screenshot"})
        self.assertIn("style-not-allowed", self._codes())

    def test_image_grid_sources_and_incomplete_row(self) -> None:
        images = [self._image(f"g{i}.png") for i in range(5)]
        self._manifest({path: "photo" for path in images})
        items = [
            f"  - path: {path}\n    alt: 图 {index}\n    caption: 说明 {index}"
            for index, path in enumerate(images, start=1)
        ]
        self._write("01-grid.md", self._grid_slide(items, slide_source=None))
        self.assertIn("grid-source-mismatch", self._codes())

        self._write("01-grid.md", self._grid_slide(items))
        codes = self._codes()
        self.assertNotIn("grid-source-mismatch", codes)
        self.assertIn("grid-incomplete-row", codes)

        theme = self._theme()
        theme["visual"]["composition_roles"]["editorial"]["density"] = "spacious"
        self._write_theme(theme)
        self.assertNotIn("grid-incomplete-row", self._codes())

        self._write("01-grid.md", self._grid_slide(items, slide_source=None))
        self.assertIn("grid-source-mismatch", self._codes())
        item_sourced = [
            f"  - path: {path}\n    alt: 图 {index}\n    caption: 说明 {index}\n    source: 示例来源 {index}"
            for index, path in enumerate(images, start=1)
        ]
        self._write("01-grid.md", self._grid_slide(item_sourced, slide_source=None))
        self.assertNotIn("grid-source-mismatch", self._codes())
        self._write("01-grid.md", self._grid_slide(item_sourced))
        self.assertIn("grid-source-mismatch", self._codes())

    def test_claim_slot_footer_overflow_and_statement_claim(self) -> None:
        self._write(
            "01-bullets.md",
            "---\n"
            "type: bullets\n"
            "title: 关键判断\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            f"claim: {'很长的判断' * 60}\n"
            "notes: n\n"
            "---\n\n- 这是一条足够长的要点内容\n",
        )
        self.assertIn("claim-overflow", self._codes())

        self._write(
            "01-bullets.md",
            "---\n"
            "type: statement\n"
            "title: 一句话主张\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            f"claim: {'很长的判断' * 60}\n"
            "notes: n\n"
            "---\n\n补充说明。\n",
        )
        self.assertNotIn("claim-overflow", self._codes())

        self._write(
            "01-chart.md",
            "---\n"
            "type: chart\n"
            "title: 图表\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "claim: 图表说明趋势\n"
            f"source: {'外部数据 ' * 400}\n"
            "notes: n\n"
            "---\n\n| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 2 |\n",
        )
        self.assertIn("text-overflow", self._codes())

    def test_image_full_contrast_and_safe_area(self) -> None:
        text = (
            "---\n"
            "type: image_full\n"
            "title: 全屏图片页标题\n"
            "composition_role: impact\n"
            "rhythm_role: peak\n"
            "image_role: feature\n"
            "claim: 全屏图片页的主张\n"
            "notes: n\n"
            "image: assets/white.png\n"
            "alt: 白色图片\n"
            "caption: 图片说明\n"
            "source: 示例机构发布\n"
            "---\n\n"
        )
        self._image("white.png", (255, 255, 255))
        self._manifest({"assets/white.png": "photo"})
        self._write("01-full.md", text)
        theme = self._theme()
        theme["visual"]["image_roles"]["feature"]["overlay"]["opacity"] = 0.1
        self._write_theme(theme)
        issues = self._issues()
        self.assertTrue(any(issue.code == "image-contrast" for issue in issues))

        self._image("dark.png", (0, 0, 0))
        self._manifest({"assets/dark.png": "photo"})
        self._write("01-full.md", text.replace("assets/white.png", "assets/dark.png"))
        self.assertNotIn("image-contrast", self._codes())

        theme = self._theme()
        geometry = geometry_from_theme(theme)
        left = full_bleed_layout(
            geometry,
            focal_side="left",
            title="标题",
            claim="主张",
            caption="说明",
            source="来源",
            title_pt=34,
            claim_pt=18,
            small_pt=12,
            claim_h=0.575,
        )
        center = full_bleed_layout(
            geometry,
            focal_side="center",
            title="标题",
            claim="主张",
            caption="说明",
            source="来源",
            title_pt=34,
            claim_pt=18,
            small_pt=12,
            claim_h=0.575,
        )
        self.assertAlmostEqual(left.safe.w, geometry.content_w * 0.55, places=3)
        self.assertAlmostEqual(center.safe.w, geometry.content_w * 0.65, places=3)
        self.assertLessEqual(left.bottom, left.safe.bottom + 1e-9)
        self.assertLessEqual(left.safe.bottom, full_bleed_footer_top(geometry) + 1e-9)
        for rect in (left.title, left.claim, left.footer):
            if rect is not None:
                self.assertGreaterEqual(rect.x, left.safe.x - 1e-9)
                self.assertLessEqual(rect.right, left.safe.right + 1e-9)
                self.assertLessEqual(rect.bottom, left.safe.bottom + 1e-9)

    def test_rhythm_warnings_conflicts_and_disable(self) -> None:
        self._bullets("01-bullets.md")
        self._write(
            "02-section.md",
            "---\n"
            "type: section\n"
            "title: 过渡\n"
            "composition_role: impact\n"
            "rhythm_role: peak\n"
            "notes: n\n"
            "---\n\n",
        )
        issues = self._issues()
        codes = [issue.code for issue in issues]
        self.assertIn("composition-weight-conflict", codes)
        self.assertIn("rhythm-conflict", codes)

        self._write(
            "02-statement.md",
            "---\n"
            "type: statement\n"
            "title: 连续观点一\n"
            "composition_role: editorial\n"
            "rhythm_role: peak\n"
            "claim: 观点一\n"
            "notes: n\n"
            "---\n\n",
        )
        self._write(
            "03-statement.md",
            "---\n"
            "type: statement\n"
            "title: 连续观点二\n"
            "composition_role: editorial\n"
            "rhythm_role: peak\n"
            "claim: 观点二\n"
            "notes: n\n"
            "---\n\n",
        )
        codes = self._codes()
        self.assertIn("consecutive-peak-pages", codes)
        self.assertIn("low-density-ratio", codes)

        self._write(
            "02-section.md",
            "---\n"
            "type: section\n"
            "title: 过渡\n"
            "composition_role: editorial\n"
            "rhythm_role: quiet\n"
            "notes: n\n"
            "---\n\n",
        )
        self._write(
            "03-statement.md",
            "---\n"
            "type: title\n"
            "title: 封面\n"
            "composition_role: editorial\n"
            "rhythm_role: quiet\n"
            "notes: n\n"
            "---\n\n",
        )
        self._write(
            "04-bullets.md",
            "---\n"
            "type: bullets\n"
            "title: 要点\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "claim: 主张\n"
            "notes: n\n"
            "---\n\n- 这是一条足够长的要点内容\n",
        )
        theme = self._theme()
        theme["visual"]["rhythm_rules"] = {
            "min_image_page_ratio": None,
            "max_image_page_ratio": False,
            "max_consecutive_image_pages": None,
            "max_consecutive_peak_pages": None,
            "max_consecutive_text_pages": None,
            "max_low_density_ratio": None,
        }
        self._write_theme(theme)
        codes = self._codes()
        for code in (
            "image-page-ratio",
            "consecutive-peak-pages",
            "consecutive-text-pages",
            "low-density-ratio",
        ):
            self.assertNotIn(code, codes)


class VisualDocExampleTests(unittest.TestCase):
    def test_documented_visual_theme_examples_validate(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        for relative in (
            "skills/deck/claim-first/SLIDE-FORMAT.md",
            "docs/usage.md",
        ):
            text = (repo_root / relative).read_text(encoding="utf-8")
            found = 0
            for block in text.split("```yaml\n")[1:]:
                if "```" not in block:
                    continue
                data = yaml.safe_load(block.split("```", 1)[0])
                if isinstance(data, dict) and "visual" in data:
                    found += 1
                    self.assertEqual([], validate_visual_theme(data), relative)
            self.assertGreater(found, 0, relative)


class VisualRenderTests(VisualV1Case):
    def test_v1_layouts_render(self) -> None:
        image = self._image("pic.png")
        gallery = [self._image(f"g{i}.png") for i in range(3)]
        self._manifest({"assets/pic.png": "photo", **{path: "photo" for path in gallery}})
        self._write(
            "01-image_text.md",
            "---\n"
            "type: image_text\n"
            "title: 图文页\n"
            "composition_role: editorial-right\n"
            "rhythm_role: steady\n"
            "image_role: evidence\n"
            "claim: 图文页的主张\n"
            "notes: n\n"
            f"image: {image}\n"
            "alt: 替代文本\n"
            "caption: 图片说明\n"
            "source: 示例机构发布\n"
            "---\n\n- 这是一条要点内容\n",
        )
        items = [
            f"  - path: {path}\n    alt: 图 {index}\n    caption: 说明 {index}"
            for index, path in enumerate(gallery, start=1)
        ]
        self._write("02-grid.md", self._grid_slide(items))
        self._write(
            "03-cards.md",
            "---\n"
            "type: cards\n"
            "title: 卡片页\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "claim: 卡片页的主张\n"
            "notes: n\n"
            "---\n\n"
            "## 一\n短说明\n\n## 二\n短说明\n\n## 三\n短说明\n",
        )
        self._write(
            "04-annotate.md",
            "---\n"
            "type: image_annotate\n"
            "title: 标注页\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "image_role: evidence\n"
            "claim: 标注页的主张\n"
            "notes: n\n"
            f"image: {image}\n"
            "alt: 替代文本\n"
            "caption: 图片说明\n"
            "source: 示例机构发布\n"
            "annotations:\n"
            "  - x: 0.3\n"
            "    y: 0.4\n"
            "    text: 标注说明\n"
            "---\n\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        self.assertEqual(len(prs.slides), 4)
        self.assertEqual(sum(1 for shape in prs.slides[0].shapes if shape.shape_type == 13), 1)
        self.assertEqual(sum(1 for shape in prs.slides[1].shapes if shape.shape_type == 13), 3)
        texts = [shape.text_frame.text for shape in prs.slides[2].shapes if shape.has_text_frame]
        for expected in ("一", "二", "三"):
            self.assertTrue(any(expected in text for text in texts), expected)
        self.assertEqual(sum(1 for shape in prs.slides[3].shapes if shape.shape_type == 13), 1)
        self.assertFalse(has_errors(check_workspace(load_workspace(self.root))))

    def test_cards_footer_renders_and_reserves_space(self) -> None:
        self._write(
            "01-cards.md",
            "---\n"
            "type: cards\n"
            "title: 卡片页\n"
            "claim: 卡片页的主张\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "caption: 卡片对照\n"
            "source: 示例机构发布\n"
            "notes: n\n"
            "---\n\n"
            "## 一\n短说明\n\n## 二\n短说明\n",
        )
        self.assertFalse(has_errors(self._issues()))
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        slide = prs.slides[0]
        shapes = list(slide.shapes)
        footer_shape = next(
            (
                shape
                for shape in shapes
                if shape.has_text_frame
                and shape.text_frame.text == "卡片对照 · 来源：示例机构发布"
            ),
            None,
        )
        self.assertIsNotNone(footer_shape)
        footer_top = footer_shape.top / 914400
        cards = [
            shape
            for shape in shapes
            if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
            and shape.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE
        ]
        self.assertEqual(len(cards), 2)
        for card in cards:
            self.assertLessEqual((card.top + card.height) / 914400, footer_top + 0.01)

    def test_cards_vertical_flow_renders_rows(self) -> None:
        self._write(
            "01-cards.md",
            "---\n"
            "type: cards\n"
            "title: 卡片页\n"
            "claim: 卡片页的主张\n"
            "composition_role: evidence\n"
            "rhythm_role: steady\n"
            "notes: n\n"
            "---\n\n"
            "## 一\n短说明\n\n## 二\n短说明\n",
        )
        self.assertFalse(has_errors(self._issues()))
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        shapes = list(prs.slides[0].shapes)
        cards = [
            shape
            for shape in shapes
            if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
            and shape.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE
        ]
        self.assertEqual(len(cards), 2)
        self.assertEqual(len({round(card.left / 914400, 3) for card in cards}), 1)
        self.assertLess(cards[0].top, cards[1].top)

    def test_process_and_two_column_footers_render(self) -> None:
        self._write(
            "01-process.md",
            "---\n"
            "type: process\n"
            "title: 流程\n"
            "claim: 四步流程说明治理节奏\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "caption: 治理时间线\n"
            "source: 示例机构发布\n"
            "notes: n\n"
            "---\n\n"
            "## 第一步\n流程说明\n\n## 第二步\n流程说明\n",
        )
        self._write(
            "02-two-column.md",
            "---\n"
            "type: two_column\n"
            "title: 两栏对比\n"
            "claim: 两栏对照说明取舍\n"
            "composition_role: editorial\n"
            "rhythm_role: steady\n"
            "caption: 两栏对照\n"
            "source: 示例机构发布\n"
            "notes: n\n"
            "---\n\n"
            "## 左栏\n- 这是一条足够长的要点内容\n\n"
            "## 右栏\n- 这是一条足够长的要点内容\n",
        )
        self.assertFalse(has_errors(self._issues()))
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        joined = "\n".join(
            shape.text_frame.text
            for slide in prs.slides
            for shape in slide.shapes
            if shape.has_text_frame
        )
        self.assertIn("治理时间线 · 来源：示例机构发布", joined)
        self.assertIn("两栏对照 · 来源：示例机构发布", joined)

    def test_v1_all_content_claims_render(self) -> None:
        dark = self._image("dark.png", color=(5, 5, 5))
        second = self._image("second.png", color=(5, 5, 5))
        self._manifest({dark: "photo", second: "photo"})

        def slide(
            kind: str,
            role: str,
            rhythm: str,
            image_role: str | None = None,
            extra_fm: str = "",
            body: str = "",
        ) -> str:
            lines = [
                "---",
                f"type: {kind}",
                f"title: TITLE-{kind}",
                f"claim: {'HIDDEN-' + kind if kind in {'statement', 'quote'} else 'CLAIM-' + kind}",
                f"composition_role: {role}",
                f"rhythm_role: {rhythm}",
            ]
            if image_role:
                lines.append(f"image_role: {image_role}")
            if extra_fm:
                lines.extend(extra_fm.rstrip("\n").splitlines())
            lines.append("notes: n")
            return "\n".join(lines) + "\n---\n\n" + body

        image_fields = (
            f"image: {dark}\n"
            "alt: 深色示意图\n"
            "caption: 图片说明\n"
            "source: 示例机构发布"
        )
        grid_fields = (
            "source: 示例机构发布\n"
            "images:\n"
            f"  - path: {dark}\n    alt: 图一\n    caption: 图注一\n"
            f"  - path: {second}\n    alt: 图二\n    caption: 图注二"
        )
        cases = {
            "01-bullets.md": slide(
                "bullets", "editorial", "steady", body="- 这是一条足够长的要点内容\n"
            ),
            "02-statement.md": slide(
                "statement", "editorial", "steady", body="补充说明。\n"
            ).replace("title: TITLE-statement", "title: MAIN-statement"),
            "03-big_number.md": slide(
                "big_number", "editorial", "steady", extra_fm="value: 42%\nlabel: 指标"
            ),
            "04-quote.md": slide(
                "quote",
                "editorial",
                "steady",
                extra_fm="quote: MAIN-quote\nattribution: 匿名",
            ),
            "05-two_column.md": slide(
                "two_column",
                "editorial",
                "steady",
                body="## 左栏\n- 这是一条足够长的要点内容\n\n## 右栏\n- 这是一条足够长的要点内容\n",
            ),
            "06-table.md": slide(
                "table",
                "editorial",
                "steady",
                body="| 列 A | 列 B |\n| --- | --- |\n| 内容 | 内容 |\n",
            ),
            "07-image.md": slide(
                "image", "editorial", "steady", "evidence", extra_fm=image_fields
            ),
            "08-image_text.md": slide(
                "image_text",
                "editorial-right",
                "steady",
                "evidence",
                extra_fm=image_fields,
                body="- 这是一条足够长的要点内容\n",
            ),
            "09-image_full.md": slide(
                "image_full", "impact", "peak", "feature", extra_fm=image_fields
            ),
            "10-image_grid.md": slide(
                "image_grid", "editorial", "steady", "gallery", extra_fm=grid_fields
            ),
            "11-image_annotate.md": slide(
                "image_annotate",
                "editorial",
                "steady",
                "evidence",
                extra_fm=image_fields + "\nannotations:\n  - x: 0.3\n    y: 0.4\n    text: 标注说明",
            ),
            "12-cards.md": slide(
                "cards",
                "editorial",
                "steady",
                body="## 一\n短说明\n\n## 二\n短说明\n",
            ),
            "13-process.md": slide(
                "process",
                "editorial",
                "steady",
                body="## 收集\n说明一\n\n## 判断\n说明二\n",
            ),
            "14-metrics.md": slide(
                "metrics",
                "editorial",
                "steady",
                extra_fm="source: 示例数据",
                body="- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
            ),
            "15-chart.md": slide(
                "chart",
                "editorial",
                "steady",
                extra_fm="source: 示例数据",
                body="| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n| B | 2 |\n",
            ),
        }
        for name, content in cases.items():
            self._write(name, content)
        self.assertFalse(has_errors(self._issues()))
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        self.assertEqual(len(prs.slides), len(cases))
        for index, kind in enumerate(
            [
                "bullets",
                "statement",
                "big_number",
                "quote",
                "two_column",
                "table",
                "image",
                "image_text",
                "image_full",
                "image_grid",
                "image_annotate",
                "cards",
                "process",
                "metrics",
                "chart",
            ]
        ):
            texts = [
                shape.text_frame.text
                for shape in prs.slides[index].shapes
                if shape.has_text_frame
            ]
            joined = "\n".join(texts)
            if kind in {"statement", "quote"}:
                self.assertNotIn(f"HIDDEN-{kind}", joined)
                self.assertEqual(joined.count(f"MAIN-{kind}"), 1, kind)
            else:
                self.assertEqual(joined.count(f"CLAIM-{kind}"), 1, kind)


if __name__ == "__main__":
    unittest.main()
