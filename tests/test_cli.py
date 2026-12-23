from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from deckkit.cli import main
from tests.helpers import WorkspaceCase, strip_visual_theme


class CliTests(WorkspaceCase):
    def test_init_copies_template_and_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "workspace"
            with redirect_stdout(StringIO()):
                self.assertEqual(main(["init", str(target)]), 0)
            self.assertTrue((target / "deck.yaml").exists())
            self.assertTrue((target / "slides" / "01-title.md").exists())
            with redirect_stdout(StringIO()):
                self.assertEqual(main(["init", str(target)]), 1)

    def test_check_json_ok(self) -> None:
        buffer = StringIO()
        with redirect_stdout(buffer):
            code = main(["check", str(self.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["errors"], 0)

    def test_check_fails_on_error(self) -> None:
        self.replace_slide("02-bullets.md", "notes: 强调 claim 不是标题的同义词，它是听众离开时唯一需要记住的句子。\n", "")
        buffer = StringIO()
        with redirect_stdout(buffer):
            code = main(["check", str(self.root), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(buffer.getvalue())
        self.assertFalse(payload["ok"])
        self.assertGreater(payload["errors"], 0)

    def test_check_warning_passes_and_low_density_error_fails(self) -> None:
        strip_visual_theme(self.root)
        config_path = self.root / "deck.yaml"
        base = config_path.read_text(encoding="utf-8").split("\nchecks:", 1)[0].rstrip()
        config_path.write_text(
            base
            + "\nchecks:\n"
            "  max_low_density_ratio: 0.15\n"
            "  max_consecutive_text_pages: 2\n"
            "  min_visual_page_ratio: 0.4\n"
            "  min_bullet_chars: 12\n",
            encoding="utf-8",
        )
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide("01-title.md", "---\ntype: title\ntitle: 封面\nnotes: n\n---\n\n")
        self.write_slide("02-bullets.md", "---\ntype: bullets\ntitle: 要点\nclaim: 要点主张\nnotes: n\n---\n\n- 短\n")
        self.write_slide("03-closing.md", "---\ntype: closing\ntitle: 结尾\nnotes: n\n---\n\n")
        buffer = StringIO()
        with redirect_stdout(buffer):
            code = main(["check", str(self.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertTrue(payload["ok"])
        self.assertGreater(payload["warnings"], 0)
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide("01-title.md", "---\ntype: title\ntitle: 封面\nnotes: n\n---\n\n")
        self.write_slide("02-section.md", "---\ntype: section\ntitle: 一\nnotes: n\n---\n\n")
        self.write_slide("03-section.md", "---\ntype: section\ntitle: 二\nnotes: n\n---\n\n")
        buffer = StringIO()
        with redirect_stdout(buffer):
            code = main(["check", str(self.root), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(buffer.getvalue())
        self.assertFalse(payload["ok"])
        self.assertTrue(any(issue["code"] == "low-density-ratio" for issue in payload["issues"]))

    def test_build_and_failure_exit_codes(self) -> None:
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["build", str(self.root)]), 0)
        self.replace_slide("02-bullets.md", "claim: 一页一个主张，证据紧随其后\n", "")
        buffer = StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(main(["build", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
