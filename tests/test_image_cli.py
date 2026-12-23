import base64
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from PIL import Image

from deckkit import image_supply as supply
from deckkit.checks import check_workspace, has_errors
from deckkit.credits import AI_LIMITATIONS, load_credits
from deckkit.image_cli import image_main
from deckkit.images import sha256_file
from deckkit.model import load_workspace
from tests.helpers import WorkspaceCase, strip_visual_theme
from tests.test_image_supply import FakeRunner, _client, _response


def _png(width=10, height=10, color=(20, 30, 40)):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="PNG")
    return buffer.getvalue()


def _commons_page(
    *,
    pageid=1,
    title="File:Photo.png",
    license_short="CC BY-SA 4.0",
    license_url="https://creativecommons.org/licenses/by-sa/4.0/",
    download_url="https://upload.example.org/photo.png",
    width=3000,
    height=1500,
):
    return {
        "pageid": pageid,
        "title": title,
        "imageinfo": [
            {
                "url": download_url,
                "descriptionurl": "https://commons.wikimedia.org/wiki/" + title.replace(" ", "_"),
                "width": width,
                "height": height,
                "extmetadata": {
                    "LicenseShortName": {"value": license_short},
                    "LicenseUrl": {"value": license_url},
                    "Artist": {"value": "Alice"},
                    "Attribution": {"value": "Photo by Alice"},
                },
            }
        ],
    }


def _run(args, *, workspace=None, env=None, client=None, runner=None, which=None):
    payload = list(args)
    if workspace is not None:
        payload = ["--workspace", str(workspace)] + payload
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = image_main(
            payload,
            client=client,
            env={} if env is None else env,
            runner=runner,
            which=which,
        )
    return code, out.getvalue(), err.getvalue()


def _json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise AssertionError(f"not JSON output: {text!r}")


class ImageCliCase(WorkspaceCase):
    def assert_no_output_for(self, asset_rel):
        self.assertFalse((self.root / asset_rel).exists())

    def credits_entries(self):
        return load_credits(self.root)["assets"]

    def write_deck_images(self, config):
        deck_path = self.root / "deck.yaml"
        data = yaml.safe_load(deck_path.read_text(encoding="utf-8"))
        data["images"] = config
        deck_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")

    def _replace_slide_text(self, text):
        for path in (self.root / "slides").glob("*.md"):
            path.unlink()
        self.write_slide("01-image.md", text)


class SearchCliTests(ImageCliCase):
    def _search_handler(self, request):
        params = request.url
        self.assertIn("gsrsearch=cat", params)
        return _response(
            json_data={
                "query": {
                    "pages": {
                        "1": _commons_page(),
                        "2": _commons_page(
                            pageid=2,
                            title="File:Restricted.png",
                            license_short="CC BY-NC 4.0",
                            license_url="https://creativecommons.org/licenses/by-nc/4.0/",
                        ),
                    }
                }
            },
            url=request.url,
        )

    def test_search_json_and_text_output(self):
        transport, client = _client(self._search_handler)
        code, out, err = _run(["search", "cat", "--json"], workspace=self.root, env={}, client=client)
        self.assertEqual(code, 0)
        payload = _json(out)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["provider"], "commons")
        self.assertEqual(payload["query"], "cat")
        self.assertEqual(payload["limit"], 10)
        self.assertEqual(len(payload["results"]), 1)
        result = payload["results"][0]
        self.assertEqual(result["id"], "1")
        self.assertEqual(result["provider"], "commons")
        self.assertEqual(result["title"], "Photo.png")
        self.assertEqual(result["creator"], "Alice")
        self.assertEqual(result["license"], "CC BY-SA 4.0")
        self.assertEqual(result["landing_url"], "https://commons.wikimedia.org/wiki/File:Photo.png")
        self.assertEqual(result["download_url"], "https://upload.example.org/photo.png")
        self.assertEqual(payload["warnings"], [])
        self.assertEqual(err, "")
        self.assertEqual(self.credits_entries(), [])

        transport, client = _client(self._search_handler)
        code, out, err = _run(["search", "cat"], workspace=self.root, env={}, client=client)
        self.assertEqual(code, 0)
        self.assertIn("Photo.png", out)
        self.assertIn("CC BY-SA 4.0", out)
        self.assertEqual(err, "")

    def test_search_uses_config_provider_and_env_user_agent(self):
        self.write_deck_images({"search_provider": "openverse", "user_agent": "custom-agent/2.0"})
        seen = []

        def handler(request):
            seen.append(request)
            if request.url == supply.OPENVERSE_TOKEN_URL:
                return _response(json_data={"access_token": "tok"})
            return _response(json_data={"results": []}, url=request.url)

        transport, client = _client(handler)
        env = {"OPENVERSE_CLIENT_ID": "cid", "OPENVERSE_CLIENT_SECRET": "secret"}
        code, out, _ = _run(["search", "forest", "--json"], workspace=self.root, env=env, client=client)
        self.assertEqual(code, 0)
        payload = _json(out)
        self.assertEqual(payload["provider"], "openverse")
        self.assertEqual(payload["results"], [])
        self.assertEqual(transport.requests[1].headers.get("User-Agent"), "custom-agent/2.0")

        seen.clear()
        transport, client = _client(handler)
        env["DECK_IMAGE_USER_AGENT"] = "override-agent/1.0"
        code, out, _ = _run(["search", "forest", "--json"], workspace=self.root, env=env, client=client)
        self.assertEqual(code, 0)
        self.assertEqual(transport.requests[1].headers.get("User-Agent"), "override-agent/1.0")

    def test_search_usage_errors_exit_2(self):
        _transport, client = _client(lambda request: _response(json_data={}))
        cases = [
            ["search", "--json"],
            ["search", "cat", "--orientation", "wide", "--json"],
            ["search", "cat", "--limit", "0", "--json"],
            ["search", "cat", "--limit", "21", "--json"],
            ["search", "cat", "--license-type", "free", "--json"],
            ["search", "cat", "--provider", "flickr", "--json"],
            ["search", "   ", "--json"],
        ]
        for args in cases:
            with self.subTest(args=args):
                code, out, err = _run(args, workspace=self.root, env={}, client=client)
                self.assertEqual(code, 2)
                payload = _json(out)
                self.assertFalse(payload["ok"])
                self.assertIn("code", payload["error"])
                self.assertIn("message", payload["error"])

        code, out, err = _run(["search", "cat"], workspace=self.root, env={}, client=client)
        self.assertEqual(code, 0)

        code, out, err = _run(["search", "--bad-option", "cat", "--json"], workspace=self.root, env={}, client=client)
        self.assertEqual(code, 2)
        self.assertFalse(_json(out)["ok"])

    def test_search_network_error_json_and_text(self):
        def handler(request):
            raise supply.NetworkError("network-error", "连接失败 https://x?key=secret-key")

        _transport, client = _client(handler)
        code, out, err = _run(
            ["search", "cat", "--json"],
            workspace=self.root,
            env={"OPENAI_API_KEY": "secret-key"},
            client=client,
        )
        self.assertEqual(code, 1)
        payload = _json(out)
        self.assertEqual(payload["error"]["code"], "network-error")
        self.assertNotIn("secret-key", payload["error"]["message"])
        self.assertIn("[REDACTED]", payload["error"]["message"])
        code, out, err = _run(
            ["search", "cat"],
            workspace=self.root,
            env={"OPENAI_API_KEY": "secret-key"},
            client=client,
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("ERROR:", err)
        self.assertNotIn("secret-key", err)

    def test_global_json_and_workspace_flags_before_command(self):
        _transport, client = _client(self._search_handler)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = image_main(["--json", "--workspace", str(self.root), "search", "cat"], client=client, env={})
        self.assertEqual(code, 0)
        self.assertTrue(_json(out.getvalue())["ok"])

    def test_bad_config_exit_2_and_no_traceback(self):
        deck_path = self.root / "deck.yaml"
        deck_path.write_text("name: x\nimages:\n  max_width: nope\n", encoding="utf-8")
        _transport, client = _client(lambda request: _response(json_data={}))
        code, out, err = _run(["search", "cat", "--json"], workspace=self.root, env={}, client=client)
        self.assertEqual(code, 2)
        payload = _json(out)
        self.assertEqual(payload["error"]["code"], "config-error")


class FetchCliTests(ImageCliCase):
    def _fetch_client(self, *, png, page=None, download_url="https://upload.example.org/photo.png"):
        page = page or _commons_page(download_url=download_url)

        def handler(request):
            if request.url.startswith(supply.COMMONS_API_URL):
                return _response(json_data={"query": {"pages": {"1": page}}}, url=request.url)
            if request.url == download_url:
                return _response(body=png, url=request.url)
            return _response(404, body=b"missing")

        return _client(handler)

    def test_fetch_openverse_anonymous_warning_and_token(self):
        png = _png(40, 20)
        detail = {
            "id": "abc123",
            "title": "Open Photo",
            "creator": "Bob",
            "license": "by",
            "license_version": "4.0",
            "url": "https://upload.example.org/open.png",
            "foreign_landing_url": "https://openverse.org/image/abc123",
            "width": 40,
            "height": 20,
        }

        def make_client():
            def handler(request):
                if request.url == supply.OPENVERSE_TOKEN_URL:
                    return _response(json_data={"access_token": "tok"})
                if request.url.startswith(supply.OPENVERSE_IMAGES_URL):
                    return _response(json_data=detail, url=request.url)
                if request.url == detail["url"]:
                    return _response(body=png, url=request.url)
                return _response(404, body=b"missing")

            return _client(handler)

        transport, client = make_client()
        code, out, err = _run(
            ["fetch", "--provider", "openverse", "--id", "abc123", "--asset-id", "open", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertEqual(payload["warnings"], [supply.OPENVERSE_ANONYMOUS_WARNING])
        self.assertEqual(len(transport.requests), 2)
        self.assertNotIn("Authorization", transport.requests[0].headers)

        transport, client = make_client()
        env = {"OPENVERSE_CLIENT_ID": "cid", "OPENVERSE_CLIENT_SECRET": "secret"}
        code, out, err = _run(
            ["fetch", "--provider", "openverse", "--id", "abc123", "--asset-id", "open-token", "--json"],
            workspace=self.root,
            env=env,
            client=client,
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertEqual(payload["warnings"], [])
        self.assertEqual(len(transport.requests), 3)
        self.assertEqual(transport.requests[1].headers.get("Authorization"), "Bearer tok")
        self.assertNotIn("secret", out)

        transport, client = make_client()
        code, out, err = _run(
            ["fetch", "--provider", "openverse", "--id", "abc123", "--asset-id", "open-text"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0, out + err)
        self.assertIn("WARN:", err)
        self.assertIn("匿名访问", err)

    def test_fetch_normalizes_writes_credit_and_json(self):
        png = _png(3000, 1500)
        transport, client = self._fetch_client(png=png)
        code, out, err = _run(
            [
                "fetch",
                "--provider",
                "commons",
                "--id",
                "1",
                "--output",
                "assets/Custom Photo.jpg",
                "--max-width",
                "1000",
                "--json",
            ],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["asset"], "assets/Custom Photo.jpg")
        self.assertEqual(payload["asset_id"], "custom-photo")
        self.assertEqual(payload["kind"], "web-search")
        self.assertEqual((payload["width"], payload["height"]), (1000, 500))
        target = self.root / "assets" / "Custom Photo.jpg"
        self.assertTrue(target.is_file())
        self.assertEqual(payload["sha256"], sha256_file(target))
        with Image.open(target) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (1000, 500))
        entries = self.credits_entries()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["asset"], "assets/Custom Photo.jpg")
        self.assertEqual(entry["kind"], "web-search")
        self.assertEqual(entry["title"], "Photo.png")
        self.assertEqual(entry["creator"], "Alice")
        self.assertEqual(entry["source_url"], "https://commons.wikimedia.org/wiki/File:Photo.png")
        self.assertEqual(entry["license"], "CC BY-SA 4.0")
        self.assertEqual(entry["license_url"], "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertEqual(entry["provider"], "wikimedia-commons")
        self.assertEqual((entry["width"], entry["height"]), (1000, 500))
        self.assertEqual(entry["sha256"], payload["sha256"])
        self.assertEqual(entry["accessed"], __import__("datetime").date.today().isoformat())
        self.assertEqual(len(transport.requests), 2)
        self.assertEqual(
            [p.name for p in target.parent.iterdir() if p.name.startswith(".") and p.name != ".gitkeep"],
            [],
        )

    def test_fetch_defaults_and_existing_target_checks(self):
        png = _png(30, 20)
        transport, client = self._fetch_client(png=png)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--asset-id", "hero", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0)
        self.assertEqual(_json(out)["asset"], "assets/hero.png")
        self.assertTrue((self.root / "assets" / "hero.png").is_file())
        self.assertEqual(len(transport.requests), 2)

        calls_before = len(transport.requests)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--asset-id", "hero", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 1)
        payload = _json(out)
        self.assertEqual(payload["error"]["code"], "output-exists")
        self.assertEqual(len(transport.requests), calls_before)

        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--asset-id", "hero", "--overwrite", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(transport.requests), calls_before + 2)
        self.assertEqual(len(self.credits_entries()), 1)

        transport, client = self._fetch_client(png=png)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0)
        self.assertEqual(_json(out)["asset"], "assets/commons-1.png")

        transport, client = self._fetch_client(png=png)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--output", "assets/from-output.png", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 0)
        payload = _json(out)
        self.assertEqual(payload["asset_id"], "from-output")
        self.assertEqual(payload["asset"], "assets/from-output.png")

    def test_fetch_usage_errors(self):
        png = _png(10, 10)
        _transport, client = self._fetch_client(png=png)
        for args in (
            ["fetch", "--provider", "commons", "--json"],
            ["fetch", "--id", "1", "--json"],
            ["fetch", "--provider", "commons", "--id", "1", "--asset-id", "Bad_ID", "--json"],
            ["fetch", "--provider", "commons", "--id", "1", "--output", "../outside.png", "--json"],
            ["fetch", "--provider", "commons", "--id", "1", "--output", "/tmp/outside.png", "--json"],
            ["fetch", "--provider", "commons", "--id", "1", "--output", "assets/out.gif", "--json"],
            ["fetch", "--provider", "commons", "--id", "1", "--max-width", "0", "--json"],
        ):
            with self.subTest(args=args):
                code, out, err = _run(args, workspace=self.root, env={}, client=client)
                self.assertEqual(code, 2, out + err)
                self.assertFalse(_json(out)["ok"])
        self.assertEqual(self.credits_entries(), [])

    def test_fetch_rejects_restricted_license_and_invalid_download(self):
        restricted = _commons_page(
            license_short="CC BY-ND 4.0",
            license_url="https://creativecommons.org/licenses/by-nd/4.0/",
        )
        _transport, client = self._fetch_client(png=_png(10, 10), page=restricted)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 1)
        payload = _json(out)
        self.assertEqual(payload["error"]["code"], "provider-error")
        self.assertFalse((self.root / "assets" / "commons-1.png").exists())

        _transport, client = self._fetch_client(png=b"not an image at all")
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 1)
        self.assertEqual(_json(out)["error"]["code"], "invalid-image")
        self.assertFalse((self.root / "assets" / "commons-1.png").exists())
        self.assertEqual(self.credits_entries(), [])

    def test_fetch_oversize_download_and_malformed_credits(self):
        self.write_deck_images({"max_download_mb": 1})
        big = _png(10, 10) + b"x" * (1024 * 1024 + 10)
        _transport, client = self._fetch_client(png=big)
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 1)
        self.assertEqual(_json(out)["error"]["code"], "download-too-large")
        self.assertFalse((self.root / "assets" / "commons-1.png").exists())

        (self.root / "assets" / "CREDITS.md").write_text("not a credits file", encoding="utf-8")
        _transport, client = self._fetch_client(png=_png(10, 10))
        code, out, _ = _run(
            ["fetch", "--provider", "commons", "--id", "1", "--json"],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 1)
        self.assertEqual(_json(out)["error"]["code"], "invalid-credits")
        self.assertFalse((self.root / "assets" / "commons-1.png").exists())


class GenerateCliTests(ImageCliCase):
    def test_generate_inference_records_credit(self):
        runner = FakeRunner(data=_png(80, 60))
        env = {"INFERENCE_API_KEY": "inference-secret"}
        which = lambda name: "/usr/local/bin/belt" if name == "belt" else None
        code, out, err = _run(
            [
                "generate",
                "a red bicycle on a bridge",
                "--provider",
                "inference",
                "--model",
                "bfl/flux-test",
                "--aspect-ratio",
                "4:3",
                "--asset-id",
                "ai-bike",
                "--json",
            ],
            workspace=self.root,
            env=env,
            runner=runner,
            which=which,
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertEqual(payload["asset"], "assets/ai-bike.png")
        self.assertEqual(payload["asset_id"], "ai-bike")
        self.assertEqual(payload["provider"], "inference")
        self.assertEqual(payload["model"], "bfl/flux-test")
        self.assertEqual((payload["width"], payload["height"]), (80, 60))
        target = self.root / "assets" / "ai-bike.png"
        self.assertTrue(target.is_file())
        entries = self.credits_entries()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["asset"], "assets/ai-bike.png")
        self.assertEqual(entry["kind"], "ai-generated")
        self.assertEqual(entry["title"], "a red bicycle on a bridge")
        self.assertEqual(entry["creator"], "inference")
        self.assertEqual(entry["license"], "Provider Terms")
        self.assertEqual(entry["license_url"], "https://inference.sh/terms")
        self.assertEqual(entry["provider"], "inference")
        self.assertEqual(entry["model"], "bfl/flux-test")
        self.assertEqual(entry["prompt"], "a red bicycle on a bridge")
        self.assertEqual(entry["limitations"], AI_LIMITATIONS)
        self.assertEqual(entry["width"], 80)
        self.assertEqual(entry["height"], 60)
        self.assertEqual(entry["sha256"], payload["sha256"])
        command, kwargs = runner.calls[0]
        input_payload = json.loads(command[5])
        self.assertEqual(input_payload["prompt"], "a red bicycle on a bridge")
        self.assertEqual(input_payload["aspect_ratio"], "4:3")
        self.assertEqual(kwargs["env"]["INFERENCE_API_KEY"], "inference-secret")
        credit_text = (self.root / "assets" / "CREDITS.md").read_text(encoding="utf-8")
        self.assertIn("ai-generated", credit_text)
        self.assertIn("assets/ai-bike.png", credit_text)

    def test_generate_errors_precheck_and_overwrite(self):
        runner = FakeRunner(data=_png(20, 20))
        which = lambda name: "/usr/local/bin/belt"
        code, out, _ = _run(
            ["generate", "fox", "--json"],
            workspace=self.root,
            env={},
            runner=runner,
            which=which,
        )
        self.assertEqual(code, 2)
        self.assertEqual(_json(out)["error"]["code"], "missing-credentials")
        self.assertEqual(runner.calls, [])
        self.assertEqual(self.credits_entries(), [])

        for args in (
            ["generate", "   ", "--json"],
            ["generate", "x" * 2001, "--json"],
            ["generate", "fox", "--provider", "other", "--json"],
            ["generate", "fox", "--asset-id", "Bad", "--json"],
            ["generate", "fox", "--output", "../x.png", "--json"],
            ["generate", "fox", "--aspect-ratio", "bad", "--json"],
            ["generate", "fox", "--model", "  ", "--json"],
        ):
            with self.subTest(args=args):
                code, out, _ = _run(
                    args,
                    workspace=self.root,
                    env={"INFERENCE_API_KEY": "key"},
                    runner=runner,
                    which=which,
                )
                self.assertEqual(code, 2, out)
                self.assertFalse(_json(out)["ok"])

        first = _run(
            ["generate", "fox", "--asset-id", "fox", "--json"],
            workspace=self.root,
            env={"INFERENCE_API_KEY": "key"},
            runner=runner,
            which=which,
        )
        self.assertEqual(first[0], 0)
        calls = len(runner.calls)
        second = _run(
            ["generate", "fox", "--asset-id", "fox", "--json"],
            workspace=self.root,
            env={"INFERENCE_API_KEY": "key"},
            runner=runner,
            which=which,
        )
        self.assertEqual(second[0], 1)
        self.assertEqual(_json(second[1])["error"]["code"], "output-exists")
        self.assertEqual(len(runner.calls), calls)
        overwrite = _run(
            ["generate", "fox 2", "--asset-id", "fox", "--overwrite", "--json"],
            workspace=self.root,
            env={"INFERENCE_API_KEY": "key"},
            runner=runner,
            which=which,
        )
        self.assertEqual(overwrite[0], 0)
        self.assertEqual(len(runner.calls), calls + 1)
        entries = self.credits_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["prompt"], "fox 2")

    def test_generate_uses_config_defaults_for_openai(self):
        self.write_deck_images({"generation_provider": "openai", "generation_model": "gpt-custom"})
        png = _png(16, 16)

        def handler(request):
            payload = json.loads(request.data.decode("utf-8"))
            self.assertEqual(payload["model"], "gpt-custom")
            self.assertEqual(payload["prompt"], "a cup")
            return _response(json_data={"data": [{"b64_json": base64.b64encode(png).decode()}]})

        transport, client = _client(handler)
        code, out, err = _run(
            ["generate", "a cup", "--asset-id", "cup", "--json"],
            workspace=self.root,
            env={"OPENAI_API_KEY": "sk-test"},
            client=client,
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertEqual(payload["provider"], "openai")
        self.assertEqual(payload["model"], "gpt-custom")
        entry = self.credits_entries()[0]
        self.assertEqual(entry["kind"], "ai-generated")
        self.assertEqual(entry["provider"], "openai")
        self.assertEqual(entry["model"], "gpt-custom")
        self.assertEqual(entry["license_url"], "https://openai.com/policies/service-terms/")
        self.assertEqual(entry["limitations"], AI_LIMITATIONS)
        self.assertEqual(len(transport.requests), 1)

    def test_generate_default_asset_id_is_deterministic(self):
        runner = FakeRunner(data=_png(12, 12))
        which = lambda name: "/usr/local/bin/belt"
        args = ["generate", "same prompt", "--json"]
        a = _run(args, workspace=self.root, env={"INFERENCE_API_KEY": "k"}, runner=runner, which=which)
        self.assertEqual(a[0], 0)
        asset = _json(a[1])["asset"]
        self.assertRegex(asset, r"^assets/ai-inference-[0-9a-f]{8}\.png$")
        b = _run(args, workspace=self.root, env={"INFERENCE_API_KEY": "k"}, runner=runner, which=which)
        self.assertEqual(b[0], 1)
        self.assertEqual(_json(b[1])["error"]["code"], "output-exists")


class ImportCliTests(ImageCliCase):
    def test_import_local_manual_copies_normalizes_and_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "diagram.png"
            source.write_bytes(_png(300, 200))
            original = source.read_bytes()
            code, out, err = _run(
                [
                    "import",
                    str(source),
                    "--kind",
                    "manual",
                    "--title",
                    "Diagram",
                    "--creator",
                    "Me",
                    "--license",
                    "Internal",
                    "--accessed",
                    "2026-12-22",
                    "--notes",
                    "own work",
                    "--max-width",
                    "100",
                    "--json",
                ],
                workspace=self.root,
                env={},
            )
            self.assertEqual(code, 0, out + err)
            payload = _json(out)
            self.assertEqual(payload["asset"], "assets/diagram.png")
            self.assertEqual(payload["kind"], "manual")
            self.assertEqual((payload["width"], payload["height"]), (100, 67))
            self.assertEqual(source.read_bytes(), original)
            entry = self.credits_entries()[0]
            self.assertEqual(entry["asset"], "assets/diagram.png")
            self.assertEqual(entry["kind"], "manual")
            self.assertEqual(entry["title"], "Diagram")
            self.assertEqual(entry["creator"], "Me")
            self.assertEqual(entry["license"], "Internal")
            self.assertEqual(entry["accessed"], "2026-12-22")
            self.assertEqual(entry["details"], "own work")
            self.assertNotIn("source_url", entry)
            self.assertEqual(entry["width"], 100)

    def test_import_defaults_accessed_and_uses_asset_id_for_default_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "diagram.jpg"
            Image.new("RGB", (300, 200), (20, 30, 40)).save(source, format="JPEG")
            code, out, err = _run(
                [
                    "import",
                    str(source),
                    "--kind",
                    "manual",
                    "--title",
                    "Diagram",
                    "--creator",
                    "Me",
                    "--license",
                    "MIT",
                    "--notes",
                    "own work",
                    "--asset-id",
                    "hero-image",
                    "--json",
                ],
                workspace=self.root,
                env={},
            )
            self.assertEqual(code, 0, out + err)
            payload = _json(out)
            self.assertEqual(payload["asset"], "assets/hero-image.png")
            self.assertTrue((self.root / "assets" / "hero-image.png").is_file())
            entry = self.credits_entries()[0]
            self.assertEqual(entry["asset"], "assets/hero-image.png")
            self.assertEqual(entry["kind"], "manual")
            self.assertEqual(entry["details"], "own work")
            self.assertEqual(entry["accessed"], __import__("datetime").date.today().isoformat())

    def test_import_invalid_asset_id_fails_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "pic.png"
            source.write_bytes(_png(20, 20))
            code, out, err = _run(
                [
                    "import",
                    str(source),
                    "--kind",
                    "manual",
                    "--title",
                    "T",
                    "--creator",
                    "C",
                    "--license",
                    "Internal",
                    "--notes",
                    "note",
                    "--asset-id",
                    "Bad_ID",
                    "--json",
                ],
                workspace=self.root,
                env={},
            )
            self.assertEqual(code, 2, out + err)
            self.assertEqual(_json(out)["error"]["code"], "invalid-asset-id")
            self.assertFalse((self.root / "assets" / "Bad_ID.png").exists())
            self.assertEqual(self.credits_entries(), [])

    def test_import_web_search_requires_provenance_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "web.png"
            source.write_bytes(_png(40, 20))
            base = [
                "import",
                str(source),
                "--kind",
                "web-search",
                "--title",
                "Web photo",
                "--creator",
                "Alice",
                "--license",
                "CC BY 4.0",
                "--provider",
                "wikimedia-commons",
                "--source-url",
                "https://commons.wikimedia.org/wiki/File:Example.jpg",
                "--license-url",
                "https://creativecommons.org/licenses/by/4.0/",
                "--output",
                "assets/web-photo.png",
            ]
            for missing in ("--provider", "--source-url", "--license-url"):
                args = list(base)
                index = args.index(missing)
                del args[index : index + 2]
                args.append("--json")
                with self.subTest(missing=missing):
                    code, out, err = _run(args, workspace=self.root, env={})
                    self.assertEqual(code, 2, out + err)
                    self.assertEqual(_json(out)["error"]["code"], "missing-field")
                    self.assertFalse((self.root / "assets" / "web-photo.png").exists())
                    self.assertEqual(self.credits_entries(), [])
            code, out, err = _run(base + ["--json"], workspace=self.root, env={})
            self.assertEqual(code, 0, out + err)
            entry = self.credits_entries()[0]
            self.assertEqual(entry["kind"], "web-search")
            self.assertEqual(entry["provider"], "wikimedia-commons")
            self.assertEqual(entry["source_url"], "https://commons.wikimedia.org/wiki/File:Example.jpg")
            self.assertEqual(entry["license_url"], "https://creativecommons.org/licenses/by/4.0/")
            self.assertEqual(entry["accessed"], __import__("datetime").date.today().isoformat())

    def test_import_rejects_url_sources_without_network(self):
        transport, client = _client(lambda request: _response(body=_png(20, 20), url=request.url))
        code, out, err = _run(
            [
                "import",
                "https://cdn.example.com/assets/pic.png",
                "--kind",
                "manual",
                "--title",
                "Web photo",
                "--creator",
                "A",
                "--license",
                "CC0",
                "--accessed",
                "2026-12-22",
                "--json",
            ],
            workspace=self.root,
            env={},
            client=client,
        )
        self.assertEqual(code, 2, out + err)
        self.assertEqual(_json(out)["error"]["code"], "invalid-source")
        self.assertEqual(len(transport.requests), 0)
        self.assert_no_output_for("assets/pic.png")
        self.assertEqual(self.credits_entries(), [])

    def test_import_all_rights_reserved_manual_entry_passes_check(self):
        strip_visual_theme(self.root)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "manual.png"
            source.write_bytes(_png(1600, 900))
            code, out, err = _run(
                [
                    "import",
                    str(source),
                    "--kind",
                    "manual",
                    "--title",
                    "Manual figure",
                    "--creator",
                    "A",
                    "--license",
                    "All rights reserved",
                    "--accessed",
                    "2026-12-22",
                    "--notes",
                    "permission granted by owner",
                    "--json",
                ],
                workspace=self.root,
                env={},
            )
            self.assertEqual(code, 0, out + err)
            self.assertEqual(self.credits_entries()[0]["license"], "All rights reserved")
        self._replace_slide_text(
            "---\ntype: image\ntitle: 图片\nclaim: c\nnotes: n\n"
            "image: assets/manual.png\nalt: 图\ncaption: 说明\n---\n"
        )
        self.assertFalse(has_errors(check_workspace(load_workspace(self.root))))

    def test_import_registration_only_does_not_copy_or_normalize(self):
        self.write_deck_images({"max_width": 10})
        original = _png(50, 60)
        target = self.root / "assets" / "existing.png"
        target.write_bytes(original)
        code, out, err = _run(
            [
                "import",
                "assets/existing.png",
                "--kind",
                "reuse",
                "--title",
                "Existing",
                "--creator",
                "C",
                "--license",
                "Internal",
                "--accessed",
                "2026-12-22",
                "--source-url",
                "https://internal.example/doc",
                "--json",
            ],
            workspace=self.root,
            env={},
        )
        self.assertEqual(code, 0, out + err)
        payload = _json(out)
        self.assertEqual(payload["asset"], "assets/existing.png")
        self.assertEqual((payload["width"], payload["height"]), (50, 60))
        self.assertEqual(target.read_bytes(), original)
        entry = self.credits_entries()[0]
        self.assertEqual(entry["asset"], "assets/existing.png")
        self.assertEqual(entry["kind"], "reuse")
        self.assertEqual((entry["width"], entry["height"]), (50, 60))
        self.assertEqual(entry["source_url"], "https://internal.example/doc")

        # Explicit --output pointing to the same existing asset path is also registration only.
        nested = self.root / "assets" / "nested"
        nested.mkdir()
        nested_file = nested / "same.png"
        nested_file.write_bytes(original)
        code, out, _ = _run(
            [
                "import",
                "assets/nested/same.png",
                "--output",
                "assets/nested/same.png",
                "--kind",
                "manual",
                "--title",
                "Same",
                "--creator",
                "C",
                "--license",
                "Internal",
                "--accessed",
                "2026-12-22",
                "--notes",
                "same path",
                "--json",
            ],
            workspace=self.root,
            env={},
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(nested_file.read_bytes(), original)

    def test_import_ai_generated_and_missing_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "ai.png"
            source.write_bytes(_png(40, 40))
            base = [
                "import",
                str(source),
                "--kind",
                "ai-generated",
                "--title",
                "AI pic",
                "--creator",
                "openai",
                "--license",
                "OpenAI Terms",
                "--license-url",
                "https://openai.com/policies/service-terms/",
                "--provider",
                "openai",
                "--model",
                "gpt-image",
                "--prompt",
                "prompt text",
                "--limitations",
                AI_LIMITATIONS,
                "--notes",
                "edited",
            ]
            for missing in ("--provider", "--model", "--prompt", "--limitations", "--license-url"):
                args = list(base)
                index = args.index(missing)
                del args[index : index + 2]
                args += ["--json"]
                with self.subTest(missing=missing):
                    code, out, _ = _run(args, workspace=self.root, env={})
                    self.assertEqual(code, 2)
                    self.assertFalse(_json(out)["ok"])
            self.assertEqual(self.credits_entries(), [])

            invalid_limitations = list(base)
            invalid_limitations[invalid_limitations.index("--limitations") + 1] = "AI generated, but no caveats"
            code, out, _ = _run(invalid_limitations + ["--json"], workspace=self.root, env={})
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "missing-credit-field")
            self.assertEqual(self.credits_entries(), [])

            code, out, err = _run(base + ["--output", "assets/ai-import.png", "--json"], workspace=self.root, env={})
            self.assertEqual(code, 0, out + err)
            entry = self.credits_entries()[0]
            self.assertEqual(entry["kind"], "ai-generated")
            self.assertEqual(entry["provider"], "openai")
            self.assertEqual(entry["model"], "gpt-image")
            self.assertEqual(entry["prompt"], "prompt text")
            self.assertEqual(entry["limitations"], AI_LIMITATIONS)
            self.assertEqual(entry["license_url"], "https://openai.com/policies/service-terms/")
            self.assertEqual(entry["details"], "edited")
            self.assertEqual(entry["accessed"], __import__("datetime").date.today().isoformat())

    def test_import_validation_and_failure_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "pic.png"
            source.write_bytes(_png(20, 20))
            valid = [
                "import",
                str(source),
                "--kind",
                "manual",
                "--title",
                "T",
                "--creator",
                "C",
                "--license",
                "Internal",
                "--accessed",
                "2026-12-22",
                "--notes",
                "note",
            ]
            mutations = [
                ["--kind", "scraped"],
                ["--title", " "],
                ["--creator", ""],
                ["--license", ""],
                ["--accessed", "2026-02-30"],
            ]
            for mutation in mutations:
                args = list(valid)
                key, value = mutation
                if key in args:
                    args[args.index(key) + 1] = value
                else:
                    args += [key, value]
                args += ["--json"]
                with self.subTest(mutation=mutation):
                    code, out, _ = _run(args, workspace=self.root, env={})
                    self.assertEqual(code, 2, out)
                    self.assertFalse(_json(out)["ok"])
            no_source = list(valid)
            no_source.remove("--notes")
            no_source.remove("note")
            no_source.append("--json")
            code, out, _ = _run(no_source, workspace=self.root, env={})
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "missing-field")

            missing = list(valid)
            missing[1] = str(Path(tmp) / "missing.png")
            missing.append("--json")
            code, out, _ = _run(missing, workspace=self.root, env={})
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "source-not-found")

            outside = valid + ["--output", "../bad.png", "--json"]
            code, out, _ = _run(outside, workspace=self.root, env={})
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "invalid-output")

            not_image = Path(tmp) / "bad.png"
            not_image.write_bytes(b"not an image")
            broken = list(valid)
            broken[1] = str(not_image)
            broken += ["--json"]
            code, out, _ = _run(broken, workspace=self.root, env={})
            self.assertEqual(code, 1)
            self.assertEqual(_json(out)["error"]["code"], "invalid-image")
            self.assertEqual(self.credits_entries(), [])

            target = self.root / "assets" / "pic.png"
            first = _run(valid + ["--json"], workspace=self.root, env={})
            self.assertEqual(first[0], 0)
            second = _run(valid + ["--json"], workspace=self.root, env={})
            self.assertEqual(second[0], 1)
            self.assertEqual(_json(second[1])["error"]["code"], "output-exists")
            overwrite = _run(valid + ["--overwrite", "--json"], workspace=self.root, env={})
            self.assertEqual(overwrite[0], 0)
            self.assertTrue(target.is_file())

            transport, client = _client(lambda request: _response(body=b"nope"))
            private = list(valid)
            private[1] = "https://127.0.0.1/private.png"
            private += ["--json"]
            code, out, _ = _run(private, workspace=self.root, env={}, client=client)
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "invalid-source")
            self.assertEqual(len(transport.requests), 0)

    def test_import_nested_output_and_url_failure_no_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "nested.png"
            source.write_bytes(_png(64, 32))
            code, out, err = _run(
                [
                    "import",
                    str(source),
                    "--kind",
                    "manual",
                    "--title",
                    "Nested",
                    "--creator",
                    "C",
                    "--license",
                    "Internal",
                    "--accessed",
                    "2026-12-22",
                    "--notes",
                    "n",
                    "--output",
                    "assets/deep/sub/out.jpg",
                    "--json",
                ],
                workspace=self.root,
                env={},
            )
            self.assertEqual(code, 0, out + err)
            target = self.root / "assets" / "deep" / "sub" / "out.jpg"
            self.assertTrue(target.is_file())
            self.assertEqual(_json(out)["asset"], "assets/deep/sub/out.jpg")
            with Image.open(target) as image:
                self.assertEqual(image.format, "JPEG")
                self.assertEqual(image.size, (64, 32))

            transport, client = _client(lambda request: _response(404, body=b"missing"))
            code, out, _ = _run(
                [
                    "import",
                    "https://cdn.example.com/missing.png",
                    "--kind",
                    "manual",
                    "--title",
                    "Missing",
                    "--creator",
                    "C",
                    "--license",
                    "CC0",
                    "--accessed",
                    "2026-12-22",
                    "--json",
                ],
                workspace=self.root,
                env={},
                client=client,
            )
            self.assertEqual(code, 2)
            self.assertEqual(_json(out)["error"]["code"], "invalid-source")
            self.assertEqual(len(transport.requests), 0)
            self.assertFalse((self.root / "assets" / "missing.png").exists())
            self.assertEqual(len(self.credits_entries()), 1)


class CliIntegrationTests(ImageCliCase):
    def test_top_level_image_dispatch_errors_and_lazy_import(self):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = __import__("deckkit.cli", fromlist=["main"]).main(["image", "--json"])
        self.assertEqual(code, 2)
        self.assertFalse(_json(out.getvalue())["ok"])

        script = (
            "import json, sys\n"
            "from deckkit import cli\n"
            "before = 'deckkit.image_supply' in sys.modules or 'deckkit.image_cli' in sys.modules\n"
            "code = cli.main(['check', sys.argv[1], '--json'])\n"
            "after = 'deckkit.image_supply' in sys.modules or 'deckkit.image_cli' in sys.modules\n"
            "print(json.dumps({'code': code, 'before': before, 'after': after}))\n"
        )
        repo_root = Path(__file__).resolve().parents[1]
        env = dict(os.environ)
        env["PYTHONPATH"] = str(repo_root)
        completed = subprocess.run(
            [sys.executable, "-c", script, str(self.root)],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        self.assertEqual(result["code"], 0)
        self.assertFalse(result["before"])
        self.assertFalse(result["after"])

    def test_credits_file_is_yaml_frontmatter_and_table(self):
        self.write_deck_images({})
        runner = FakeRunner(data=_png(20, 20))
        code, out, _ = _run(
            ["generate", "table check", "--asset-id", "table", "--json"],
            workspace=self.root,
            env={"INFERENCE_API_KEY": "k"},
            runner=runner,
            which=lambda name: "/usr/local/bin/belt",
        )
        self.assertEqual(code, 0, out)
        text = (self.root / "assets" / "CREDITS.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        front = text.split("---\n", 2)[1]
        data = yaml.safe_load(front)
        self.assertEqual(data["credit_schema"], 1)
        self.assertEqual(len(data["assets"]), 1)
        self.assertIn("| Asset | Kind | Title | Creator | License | Source | Accessed |", text)
        self.assertIn("| assets/table.png | ai-generated | table check | inference |", text)


if __name__ == "__main__":
    unittest.main()
