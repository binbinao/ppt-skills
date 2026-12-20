from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from deckkit.cli import template_dir


class WorkspaceCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "deck"
        shutil.copytree(template_dir(), self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_slide(self, name: str, text: str) -> Path:
        path = self.root / "slides" / name
        path.write_text(text, encoding="utf-8")
        return path

    def read_slide(self, name: str) -> str:
        return (self.root / "slides" / name).read_text(encoding="utf-8")

    def replace_slide(self, name: str, old: str, new: str) -> None:
        text = self.read_slide(name)
        self.assertIn(old, text)
        self.write_slide(name, text.replace(old, new))
