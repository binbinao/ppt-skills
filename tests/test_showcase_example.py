from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from deckkit.checks import check_workspace
from deckkit.model import iter_slide_files, load_workspace, parse_slide

ROOT = Path(__file__).resolve().parents[1]
SHOWCASE = ROOT / "examples" / "showcase-deck"


class ShowcaseExampleTests(unittest.TestCase):
    def test_showcase_passes_checks_with_image_layouts(self) -> None:
        workspace = load_workspace(SHOWCASE)
        issues = check_workspace(workspace)
        self.assertEqual([], [f"{issue.code}: {issue.message}" for issue in issues if issue.code != "legacy-visual"])

        files = iter_slide_files(workspace)
        slides = [parse_slide(path, index) for index, path in enumerate(files)]
        self.assertEqual(15, len(slides))
        types = {slide.type for slide in slides}
        self.assertTrue({"image", "image_full", "image_grid", "image_annotate"} <= types)

        credits = yaml.safe_load((SHOWCASE / "assets" / "CREDITS.md").read_text(encoding="utf-8").split("---", 2)[1])
        kinds = {entry["kind"] for entry in credits["assets"]}
        self.assertEqual({"ai-generated", "web-search", "manual", "reuse"}, kinds)


if __name__ == "__main__":
    unittest.main()
