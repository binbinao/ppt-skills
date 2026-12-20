from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from deckkit.cli import main
from tests.helpers import WorkspaceCase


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

    def test_build_and_failure_exit_codes(self) -> None:
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["build", str(self.root)]), 0)
        self.replace_slide("02-bullets.md", "claim: 一页一个主张，证据紧随其后\n", "")
        buffer = StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(main(["build", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
