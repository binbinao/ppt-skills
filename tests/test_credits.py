import tempfile
import unittest
from pathlib import Path

import yaml

from deckkit.credits import (
    AI_LIMITATIONS,
    CREDIT_SCHEMA,
    CreditsError,
    credit_path,
    load_credits,
    parse_credits,
    read_credits,
    render_credits,
    upsert_credit,
    validate_entry,
    validate_manifest,
    write_credits,
)


def _web_entry(asset="assets/photo.png", **overrides):
    entry = {
        "asset": asset,
        "kind": "web-search",
        "title": "Example photo",
        "creator": "Alice",
        "source_url": "https://example.com/photo",
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "accessed": "2026-12-22",
        "provider": "wikimedia-commons",
    }
    entry.update(overrides)
    return entry


class CreditsValidationTests(unittest.TestCase):
    def test_valid_entries_for_each_kind(self):
        self.assertEqual(validate_entry(_web_entry()), [])
        self.assertEqual(
            validate_entry(
                {
                    "asset": "assets/ai.png",
                    "kind": "ai-generated",
                    "title": "AI image",
                    "creator": "openai",
                    "license": "OpenAI Terms",
                    "license_url": "https://openai.com/policies/service-terms/",
                    "accessed": "2026-12-22",
                    "provider": "openai",
                    "model": "gpt-image-2.6-flare",
                    "prompt": "a red bicycle",
                    "limitations": AI_LIMITATIONS,
                }
            ),
            [],
        )
        self.assertEqual(
            validate_entry(
                {
                    "asset": "assets/manual.png",
                    "kind": "manual",
                    "title": "Manual",
                    "creator": "Bob",
                    "license": "Internal",
                    "accessed": "2026-12-22",
                    "details": "Created internally",
                }
            ),
            [],
        )
        self.assertEqual(
            validate_entry(
                {
                    "asset": "assets/reuse.png",
                    "kind": "reuse",
                    "title": "Reuse",
                    "creator": "Carol",
                    "license": "CC0",
                    "accessed": "2026-12-22",
                    "source_url": "https://example.com/reuse",
                }
            ),
            [],
        )

    def test_missing_common_fields_and_bad_kind(self):
        issues = validate_entry({"asset": "assets/x.png"})
        codes = {(issue.field, issue.code) for issue in issues}
        self.assertIn(("kind", "missing-credit-field"), codes)
        self.assertIn(("title", "missing-credit-field"), codes)
        self.assertIn(("creator", "missing-credit-field"), codes)
        self.assertIn(("license", "missing-credit-field"), codes)
        self.assertIn(("accessed", "missing-credit-field"), codes)
        unknown = validate_entry(_web_entry(kind="scraped"))
        self.assertEqual([(i.code, i.field) for i in unknown], [("unknown-credit-kind", "kind")])

    def test_invalid_date_and_asset_path(self):
        self.assertEqual(
            [i.code for i in validate_entry(_web_entry(accessed="2026/12/22"))],
            ["invalid-credit-date"],
        )
        self.assertEqual(
            [i.code for i in validate_entry(_web_entry(accessed="2026-02-30"))],
            ["invalid-credit-date"],
        )
        for bad_asset in ("photo.png", "/assets/photo.png", "assets/../x.png", "assets/./x.png", "assets/"):
            with self.subTest(asset=bad_asset):
                codes = [i.code for i in validate_entry(_web_entry(asset=bad_asset))]
                self.assertIn("invalid-credits", codes)

    def test_kind_specific_required_fields(self):
        web_codes = {i.field for i in validate_entry(_web_entry(provider="", source_url="", license_url=""))}
        self.assertEqual(web_codes, {"provider", "source_url", "license_url"})
        ai = {
            "asset": "assets/ai.png",
            "kind": "ai-generated",
            "title": "AI",
            "creator": "x",
            "license": "Terms",
            "accessed": "2026-12-22",
        }
        self.assertEqual(
            {i.field for i in validate_entry(ai)},
            {"provider", "model", "prompt", "limitations", "license_url"},
        )
        manual = {
            "asset": "assets/m.png",
            "kind": "manual",
            "title": "M",
            "creator": "x",
            "license": "Internal",
            "accessed": "2026-12-22",
        }
        self.assertEqual([i.field for i in validate_entry(manual)], ["source_url"])
        manual["details"] = "note"
        self.assertEqual(validate_entry(manual), [])
        reuse = dict(manual, kind="reuse")
        self.assertEqual(validate_entry(reuse), [])

    def test_ai_limitations_must_state_evidence_and_artifact_cautions(self):
        entry = {
            "asset": "assets/ai.png",
            "kind": "ai-generated",
            "title": "AI",
            "creator": "x",
            "license": "Terms",
            "license_url": "https://example.com/terms",
            "accessed": "2026-12-22",
            "provider": "openai",
            "model": "gpt-image",
            "prompt": "prompt",
            "limitations": AI_LIMITATIONS,
        }
        self.assertEqual(validate_entry(entry), [])
        for bad in (
            "AI generated",
            "very short",
            "不得作为事实证据但描述过短",
            "AI artifacts and distortions only",
            "AI generated; may contain artifacts and errors",
            "AI 生成，可能含 artifacts/错误细节",
            "不得作为事实证据",
        ):
            with self.subTest(limitations=bad):
                issues = validate_entry(dict(entry, limitations=bad))
                self.assertEqual(
                    [(issue.code, issue.field) for issue in issues],
                    [("missing-credit-field", "limitations")],
                )
        english = "AI generated; not factual evidence; may contain artifacts and visual errors"
        self.assertEqual(validate_entry(dict(entry, limitations=english)), [])

    def test_validate_manifest_structure_and_duplicates(self):
        manifest = {"credit_schema": CREDIT_SCHEMA, "assets": [_web_entry()]}
        self.assertEqual(validate_manifest(manifest), [])
        duplicate = validate_manifest({"credit_schema": 1, "assets": [_web_entry(), _web_entry()]})
        self.assertTrue(any(issue.code == "invalid-credits" for issue in duplicate))
        self.assertTrue(validate_manifest({"credit_schema": 2, "assets": []}))
        self.assertTrue(validate_manifest({"credit_schema": 1, "assets": "bad"}))


class CreditsFileTests(unittest.TestCase):
    def test_parse_and_write_round_trip_with_table(self):
        manifest = {
            "credit_schema": 1,
            "assets": [
                _web_entry(asset="assets/z.png", title="A | B"),
                _web_entry(asset="assets/a.png", title="First\nLine"),
            ],
        }
        text = render_credits(manifest)
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("| Asset | Kind | Title | Creator | License | Source | Accessed |", text)
        self.assertIn("| assets/a.png |", text)
        self.assertIn("A \\| B", text)
        self.assertIn("First Line", text)
        parsed = parse_credits(text)
        self.assertEqual([e["asset"] for e in parsed["assets"]], ["assets/a.png", "assets/z.png"])
        front = text.split("---\n", 2)[1]
        self.assertEqual(yaml.safe_load(front)["credit_schema"], 1)
        self.assertEqual(parsed, yaml.safe_load(front))

    def test_empty_manifest_and_template_shape(self):
        manifest = {"credit_schema": 1, "assets": []}
        text = render_credits(manifest)
        self.assertEqual(parse_credits(text), manifest)
        self.assertIn("# Asset Credits", text)

    def test_missing_or_malformed_frontmatter_rejected(self):
        for text in (
            "# Asset Credits\n",
            "---\nassets: []\n---\n",
            "---\ncredit_schema: 2\nassets: []\n---\n",
            "---\ncredit_schema: 1\nassets: nope\n---\n",
            "---\ncredit_schema: 1\nassets:\n  - nope\n---\n",
            "---\n: bad yaml [\n---\n",
        ):
            with self.subTest(text=text):
                with self.assertRaises(CreditsError) as ctx:
                    parse_credits(text)
                self.assertEqual(ctx.exception.code, "invalid-credits")

    def test_load_missing_returns_empty_and_read_missing_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_credits(tmp), {"credit_schema": 1, "assets": []})
            with self.assertRaises(CreditsError):
                read_credits(credit_path(tmp))

    def test_upsert_creates_file_sorts_replaces_and_preserves_unrelated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = upsert_credit(root, _web_entry(asset="assets/z.png", title="Z"))
            self.assertEqual(first["asset"], "assets/z.png")
            manual = {
                "asset": "assets/m.png",
                "kind": "manual",
                "title": "M",
                "creator": "Bob",
                "license": "Internal",
                "accessed": "2026-12-22",
                "details": "keep me",
            }
            upsert_credit(root, manual)
            updated = upsert_credit(root, _web_entry(asset="assets/z.png", title="Z2"))
            self.assertEqual(updated["title"], "Z2")
            upsert_credit(root, _web_entry(asset="assets/a.png"))
            manifest = load_credits(root)
            self.assertEqual(
                [entry["asset"] for entry in manifest["assets"]],
                ["assets/a.png", "assets/m.png", "assets/z.png"],
            )
            self.assertEqual(manifest["assets"][1], manual)
            self.assertEqual(manifest["assets"][2]["title"], "Z2")
            self.assertEqual([p.name for p in (root / "assets").iterdir()], ["CREDITS.md"])
            text = credit_path(root).read_text(encoding="utf-8")
            self.assertIn("| assets/a.png |", text)

    def test_upsert_rejects_invalid_entry_without_creating_or_modifying(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(CreditsError) as ctx:
                upsert_credit(root, _web_entry(accessed="bad"))
            self.assertEqual(ctx.exception.code, "invalid-credit-date")
            self.assertFalse(credit_path(root).exists())
            upsert_credit(root, _web_entry())
            before = credit_path(root).read_text(encoding="utf-8")
            with self.assertRaises(CreditsError) as ctx:
                upsert_credit(root, _web_entry(kind="unknown"))
            self.assertEqual(ctx.exception.code, "unknown-credit-kind")
            self.assertEqual(credit_path(root).read_text(encoding="utf-8"), before)

    def test_write_credits_is_atomic_and_leaves_no_temp_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "assets" / "CREDITS.md"
            write_credits(target, {"credit_schema": 1, "assets": [_web_entry()]})
            write_credits(target, {"credit_schema": 1, "assets": []})
            self.assertEqual([p.name for p in target.parent.iterdir()], ["CREDITS.md"])
            self.assertEqual(load_credits(tmp), {"credit_schema": 1, "assets": []})


if __name__ == "__main__":
    unittest.main()
