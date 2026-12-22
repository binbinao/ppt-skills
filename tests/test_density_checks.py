from __future__ import annotations

import unittest
from unittest.mock import patch

from pptx import Presentation
from pptx.util import Pt

from deckkit import checks as checks_module
from deckkit.checks import check_workspace, has_errors
from deckkit.layout import (
    METRICS_BLOCK_GAP,
    METRICS_NOTE_H,
    Geometry,
    fit_metric_value_font,
    metrics_layout,
)
from deckkit.model import load_workspace
from deckkit.renderer import build_deck
from tests.helpers import WorkspaceCase


class DensityChecksTests(WorkspaceCase):
    def setUp(self) -> None:
        super().setUp()
        self._clear_slides()

    def _clear_slides(self) -> None:
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()

    def _set_checks(self, yaml_block: str) -> None:
        config = self.root / "deck.yaml"
        base = config.read_text(encoding="utf-8").split("\nchecks:", 1)[0].rstrip()
        config.write_text(base + "\nchecks:\n" + yaml_block, encoding="utf-8")

    def _issues(self):
        return check_workspace(load_workspace(self.root))

    def _codes(self) -> set[str]:
        return {issue.code for issue in self._issues()}

    def _warnings(self, code: str):
        return [issue for issue in self._issues() if issue.code == code and issue.severity == "warning"]

    def _slide(
        self,
        slide_type: str,
        *,
        composition_role: str = "editorial",
        rhythm_role: str = "steady",
        meta: str = "",
        body: str = "",
    ) -> None:
        text = (
            "---\n"
            f"type: {slide_type}\n"
            f"composition_role: {composition_role}\n"
            f"rhythm_role: {rhythm_role}\n"
            "title: 页面标题\n"
            "claim: 页面主张\n"
            "notes: 备注\n"
            f"{meta}"
            "---\n\n"
            f"{body}"
        )
        self.write_slide(f"01-{slide_type}.md", text)

    def _two_column_body(self, bullet: str) -> str:
        left = "\n".join(f"- {bullet}" for _ in range(3))
        right = "\n".join(f"- {bullet}" for _ in range(3))
        return f"## 左栏\n{left}\n\n## 右栏\n{right}\n"

    def test_two_column_sparse_triggers_underfilled_layout(self) -> None:
        self._slide("two_column", body="## 左栏\n- 短要点\n\n## 右栏\n- 短要点\n")
        issue = next(i for i in self._issues() if i.code == "underfilled-layout")
        self.assertEqual(issue.severity, "warning")
        self.assertIn("%", issue.message)
        self.assertIn("0.5", issue.message)
        self.assertIn("补充", issue.message)

    def test_two_column_filled_does_not_trigger_underfilled_layout(self) -> None:
        bullet = "这条要点用两行文字完整说明证据细节与边界条件，让页面内容密度达到要求"
        self._slide(
            "two_column",
            meta="ratio: 50:50\nvariant: plain\n",
            body=self._two_column_body(bullet),
        )
        self.assertNotIn("underfilled-layout", self._codes())

    def test_metrics_sparse_triggers_underfilled_layout(self) -> None:
        self._slide(
            "metrics",
            meta="source: 内部数据\n",
            body="- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
        )
        self.assertIn("underfilled-layout", self._codes())

    def test_metrics_enriched_passes_at_half(self) -> None:
        label = "关键指标名称" * 4
        note = "说明文字内容" * 6
        self._slide(
            "metrics",
            meta="source: 内部数据\n",
            body=f"- 42% | {label} | {note}\n- 18% | {label} | {note}\n",
        )
        self.assertNotIn("underfilled-layout", self._codes())
        self.assertFalse(has_errors(self._issues()))

    def test_process_sparse_triggers_underfilled_layout(self) -> None:
        self._slide(
            "process",
            body="## 开始\n说明一\n\n## 结束\n说明二\n",
        )
        self.assertIn("underfilled-layout", self._codes())

    def test_process_populated_horizontal_passes(self) -> None:
        steps = [
            ("提交申请", "提交材料并确认负责人与截止时间"),
            ("评审材料", "核对证据来源并标注边界条件与风险"),
            ("确认方案", "对齐范围与交付标准并记录关键决定"),
            ("开始交付", "按检查点推进并同步进度与遗留问题"),
        ]
        body = "\n\n".join(f"## {heading}\n{note}" for heading, note in steps)
        self._slide("process", composition_role="editorial", body=body)
        self.assertNotIn("underfilled-layout", self._codes())
        self.assertFalse(has_errors(self._issues()))

    def test_process_populated_vertical_passes(self) -> None:
        steps = [
            ("提交申请", "提交材料并确认负责人与截止时间以及交付范围和验收标准"),
            ("评审材料", "核对证据来源并标注边界条件与风险以及验收口径和复核人"),
            ("确认方案", "对齐范围与交付标准并记录关键决定以及责任人和检查点"),
            ("开始交付", "按检查点推进并同步进度与遗留问题以及复盘安排和结论"),
        ]
        body = "\n\n".join(f"## {heading}\n{note}" for heading, note in steps)
        self._slide("process", composition_role="evidence", body=body)
        self.assertNotIn("underfilled-layout", self._codes())
        self.assertFalse(has_errors(self._issues()))

    def test_process_sparse_vertical_triggers_underfilled_layout(self) -> None:
        steps = [
            ("提交申请", "提交材料"),
            ("评审材料", "核对证据"),
            ("确认方案", "对齐范围"),
            ("开始交付", "推进进度"),
        ]
        body = "\n\n".join(f"## {heading}\n{note}" for heading, note in steps)
        self._slide("process", composition_role="evidence", body=body)
        self.assertIn("underfilled-layout", self._codes())
        self.assertFalse(has_errors(self._issues()))

    def test_underfilled_layout_can_be_disabled(self) -> None:
        for value in ("false", "null"):
            with self.subTest(value=value):
                self._set_checks(f"  min_content_fill_ratio: {value}\n")
                self._slide(
                    "metrics",
                    meta="source: 内部数据\n",
                    body="- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
                )
                self.assertNotIn("underfilled-layout", self._codes())

    def test_underfilled_layout_not_applied_to_quiet_types(self) -> None:
        self._slide("section", body="")
        self.assertNotIn("underfilled-layout", self._codes())

    def test_underfilled_layout_not_applied_to_quiet_rhythm_role(self) -> None:
        self._slide(
            "metrics",
            rhythm_role="quiet",
            meta="source: 内部数据\n",
            body="- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
        )
        self.assertNotIn("underfilled-layout", self._codes())

    def test_invalid_min_content_fill_ratio_raises(self) -> None:
        from deckkit.model import DeckError

        self._set_checks("  min_content_fill_ratio: 1.5\n")
        self._slide("metrics", meta="source: 内部数据\n", body="- 1 | a | b\n- 2 | c | d\n")
        with self.assertRaises(DeckError):
            load_workspace(self.root)

    def test_chart_and_table_missing_source_warn(self) -> None:
        self._slide("chart", body="| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n")
        self.assertIn("missing-source", self._codes())
        self._slide(
            "chart",
            meta="source: 内部数据\n",
            body="| 类别 | 数值 |\n| --- | --- |\n| A | 1 |\n",
        )
        self.assertNotIn("missing-source", self._codes())
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self._slide("table", body="| 列 A | 列 B |\n| --- | --- |\n| 内容 | 内容 |\n")
        self.assertIn("missing-source", self._codes())
        self._slide(
            "table",
            meta="source: 内部数据\n",
            body="| 列 A | 列 B |\n| --- | --- |\n| 内容 | 内容 |\n",
        )
        self.assertNotIn("missing-source", self._codes())

    def test_metrics_missing_source_warns_once(self) -> None:
        self._slide(
            "metrics",
            body="- 42% | 指标一 | 说明\n- 18% | 指标二 | 说明\n",
        )
        warnings = self._warnings("missing-source")
        self.assertEqual(1, len(warnings))
        self.assertIn("metrics", warnings[0].message)

    def test_metric_check_uses_sizes_metric(self) -> None:
        theme_path = self.root / "theme.yaml"
        text = theme_path.read_text(encoding="utf-8")
        theme_path.write_text(
            text.replace("  section: 44\n", "  section: 44\n").replace(
                "  metric: 72\n", "  metric: 100\n"
            ),
            encoding="utf-8",
        )
        self._slide(
            "metrics",
            meta="source: 内部数据\n",
            body="- 42 | 标签内容 | 说明内容\n- 18 | 标签内容 | 说明内容\n",
        )
        calls: list[float] = []
        original = checks_module.fit_metric_value_font

        def capture(*args, **kwargs):
            calls.append(float(args[2]))
            return original(*args, **kwargs)

        with patch.object(checks_module, "fit_metric_value_font", side_effect=capture):
            self._issues()
        self.assertEqual({100.0}, set(calls))

    def test_metrics_renderer_uses_sizes_metric(self) -> None:
        theme_path = self.root / "theme.yaml"
        text = theme_path.read_text(encoding="utf-8")
        theme_path.write_text(
            text.replace("  metric: 72\n", "  metric: 12\n"),
            encoding="utf-8",
        )
        self._slide(
            "metrics",
            meta="source: 内部数据\n",
            body="- 12345 | 标签内容 | 说明内容\n- 67890 | 标签内容 | 说明内容\n",
        )
        result = build_deck(load_workspace(self.root))
        prs = Presentation(str(result.path))
        sizes = []
        for shape in prs.slides[0].shapes:
            if not shape.has_text_frame:
                continue
            if shape.text_frame.text.strip() in {"12345", "67890"}:
                sizes.append(shape.text_frame.paragraphs[0].runs[0].font.size)
        self.assertTrue(sizes)
        self.assertTrue(all(size == Pt(12) for size in sizes))

    def test_metrics_layout_note_anchors_to_panel_bottom(self) -> None:
        geometry = Geometry(13.333, 7.5)
        layout = metrics_layout(geometry, 3)
        self.assertAlmostEqual(layout.value_top, layout.block_top + geometry.card_padding)
        self.assertAlmostEqual(
            layout.label_top, layout.value_top + layout.value_h + METRICS_BLOCK_GAP
        )
        self.assertAlmostEqual(
            layout.note_top,
            layout.block_top + layout.block_h - geometry.card_padding - METRICS_NOTE_H,
        )
        self.assertGreaterEqual(
            layout.note_top, layout.label_top + layout.label_h + METRICS_BLOCK_GAP
        )

    def test_metrics_layout_tight_fallback_keeps_blocks_sequential(self) -> None:
        geometry = Geometry(13.333, 7.5)
        footer_h = geometry.content_h - 2.0
        layout = metrics_layout(geometry, 3, footer_h)
        self.assertAlmostEqual(layout.block_h, 2.0)
        self.assertAlmostEqual(layout.value_top, layout.block_top + 0.2)
        self.assertAlmostEqual(
            layout.label_top, layout.value_top + layout.value_h + METRICS_BLOCK_GAP
        )
        self.assertAlmostEqual(
            layout.note_top, layout.label_top + layout.label_h + METRICS_BLOCK_GAP
        )


class DensityConfigTests(WorkspaceCase):
    def test_defaults_visual_v1_and_legacy_themes(self) -> None:
        workspace = load_workspace(self.root)
        self.assertEqual(0.5, workspace.config.min_content_fill_ratio)
        theme_path = self.root / "theme.yaml"
        theme_path.write_text(
            "slide_size:\n  width: 13.333\n  height: 7.5\n"
            "fonts:\n  heading: PingFang SC\n  body: PingFang SC\n",
            encoding="utf-8",
        )
        legacy = load_workspace(self.root)
        self.assertIsNone(legacy.config.min_content_fill_ratio)
        theme_path.write_text(
            "slide_size:\n  width: 13.333\n  height: 7.5\n"
            "layout:\n  margin_x: 0.7\n"
            "fonts:\n  heading: PingFang SC\n  body: PingFang SC\n",
            encoding="utf-8",
        )
        layout_only = load_workspace(self.root)
        self.assertIsNone(layout_only.config.min_content_fill_ratio)
        config_path = self.root / "deck.yaml"
        config_path.write_text(
            config_path.read_text(encoding="utf-8").rstrip()
            + "\nchecks:\n  min_content_fill_ratio: 0.7\n",
            encoding="utf-8",
        )
        override = load_workspace(self.root)
        self.assertEqual(0.7, override.config.min_content_fill_ratio)


if __name__ == "__main__":
    unittest.main()
