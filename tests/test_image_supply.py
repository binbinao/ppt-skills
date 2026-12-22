import base64
import io
import json
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from deckkit import image_supply as supply


def _png_bytes(width=10, height=10):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (20, 30, 40)).save(buffer, format="PNG")
    return buffer.getvalue()


def _response(status=200, *, json_data=None, body=None, headers=None, url="https://example.com/"):
    payload = body
    if json_data is not None:
        payload = json.dumps(json_data, ensure_ascii=False).encode("utf-8")
    lowered = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    return supply.HttpResponse(status, lowered, payload or b"", url)


class FakeTransport:
    def __init__(self, handler):
        self.handler = handler
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        return self.handler(request)


def _client(handler, *, max_redirects=5, max_retry_after=30.0, sleep=None):
    transport = FakeTransport(handler)
    client = supply.HttpClient(
        transport=transport,
        resolver=lambda host: ["93.184.216.34"],
        sleep=sleep or (lambda _seconds: None),
        max_redirects=max_redirects,
        max_retry_after=max_retry_after,
    )
    return transport, client


COMMONS_PAYLOAD = {
    "query": {
        "pages": {
            "1": {
                "pageid": 1,
                "title": "File:Cat.jpg",
                "imageinfo": [
                    {
                        "url": "https://upload.example.org/cat.jpg",
                        "descriptionurl": "https://commons.wikimedia.org/wiki/File:Cat.jpg",
                        "width": 1600,
                        "height": 900,
                        "extmetadata": {
                            "LicenseShortName": {"value": "CC BY-SA 4.0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
                            "Artist": {"value": '<a href="https://example.org">Alice</a>'},
                            "Attribution": {"value": "Cat by Alice"},
                        },
                    }
                ],
            },
            "2": {
                "pageid": 2,
                "title": "File:Restricted.jpg",
                "imageinfo": [
                    {
                        "url": "https://upload.example.org/restricted.jpg",
                        "width": 1600,
                        "height": 900,
                        "extmetadata": {
                            "LicenseShortName": {"value": "CC BY-NC-SA 4.0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-nc-sa/4.0/"},
                            "Artist": {"value": "Bob"},
                        },
                    }
                ],
            },
            "3": {
                "pageid": 3,
                "title": "File:NoLicense.jpg",
                "imageinfo": [
                    {
                        "url": "https://upload.example.org/nolicense.jpg",
                        "width": 1600,
                        "height": 900,
                        "extmetadata": {},
                    }
                ],
            },
            "4": {
                "pageid": 4,
                "title": "File:Square.jpg",
                "imageinfo": [
                    {
                        "url": "https://upload.example.org/square.jpg",
                        "width": 900,
                        "height": 900,
                        "extmetadata": {
                            "LicenseShortName": {"value": "CC0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/publicdomain/zero/1.0/"},
                            "Artist": {"value": "Carol"},
                        },
                    }
                ],
            },
        }
    }
}


class UrlSafetyTests(unittest.TestCase):
    def test_rejects_non_https_localhost_private_and_userinfo(self):
        for url in (
            "http://example.com/a.png",
            "https://localhost/a.png",
            "https://sub.localhost/a.png",
            "https://printer.local/a.png",
            "https://127.0.0.1/a.png",
            "https://10.0.0.5/a.png",
            "https://192.168.1.10/a.png",
            "https://169.254.169.254/latest/meta-data",
            "https://[::1]/a.png",
            "https://[::ffff:127.0.0.1]/a.png",
            "https://user:pass@example.com/a.png",
            "ftp://example.com/a.png",
            "https://example.com/a.png\r\nX: y",
            "",
        ):
            with self.subTest(url=url):
                with self.assertRaises(supply.UnsafeUrlError):
                    supply.validate_public_https_url(url)

    def test_resolver_private_address_rejected_and_public_allowed(self):
        supply.validate_public_https_url("https://cdn.example.com/a.png", lambda host: ["93.184.216.34"])
        with self.assertRaises(supply.UnsafeUrlError):
            supply.validate_public_https_url("https://evil.example/a.png", lambda host: ["10.1.2.3"])
        with self.assertRaises(supply.UnsafeUrlError):
            supply.validate_public_https_url("https://evil.example/a.png", lambda host: ["fe80::1"])

    def test_redirect_to_http_or_private_is_rejected_before_following(self):
        for location in ("http://a.example/next.png", "https://127.0.0.1/next.png", "https://evil.example/next.png"):
            with self.subTest(location=location):
                def handler(request, location=location):
                    if request.url.endswith("/start.png"):
                        return _response(302, headers={"Location": location})
                    return _response(body=b"should not happen")

                transport, client = _client(handler)
                # evil.example resolves privately in this client to cover DNS rebinding.
                if "evil.example" in location:
                    client.resolver = lambda host: ["127.0.0.1"] if host == "evil.example" else ["93.184.216.34"]
                with self.assertRaises(supply.UnsafeUrlError):
                    client.request("GET", "https://a.example/start.png", max_bytes=1000)
                self.assertEqual(len(transport.requests), 1)

    def test_redirect_limit_and_header_stripping(self):
        def always_redirect(request):
            count = len(transport.requests)
            return _response(302, headers={"Location": f"https://a.example/{count}"})

        transport, client = _client(always_redirect, max_redirects=2)
        with self.assertRaises(supply.NetworkError):
            client.request("GET", "https://a.example/start", max_bytes=1000)
        self.assertEqual(len(transport.requests), 3)

        def redirect_handler(request):
            if request.url == "https://a.example/start":
                return _response(302, headers={"Location": "https://b.example/final"})
            return _response(body=b"ok")

        transport, client = _client(redirect_handler)
        result = client.request(
            "GET",
            "https://a.example/start",
            headers={"Authorization": "Bearer token", "X-Goog-Api-Key": "key", "Accept": "*/*"},
            max_bytes=1000,
        )
        self.assertEqual(result.body, b"ok")
        self.assertEqual(len(transport.requests), 2)
        self.assertNotIn("Authorization", transport.requests[1].headers)
        self.assertNotIn("X-Goog-Api-Key", transport.requests[1].headers)
        self.assertEqual(transport.requests[1].headers.get("Accept"), "*/*")

        def same_host(request):
            if request.url == "https://a.example/start":
                return _response(302, headers={"Location": "/final"})
            return _response(body=b"ok")

        transport, client = _client(same_host)
        client.request(
            "GET",
            "https://a.example/start",
            headers={"Authorization": "Bearer token"},
            max_bytes=1000,
        )
        self.assertEqual(transport.requests[1].headers.get("Authorization"), "Bearer token")

    def test_post_redirect_303_switches_to_get_without_body(self):
        def handler(request):
            if request.method == "POST":
                return _response(303, headers={"Location": "https://a.example/result"})
            return _response(body=b"done")

        transport, client = _client(handler)
        response = client.request(
            "POST",
            "https://a.example/start",
            data=b"payload",
            headers={"Content-Type": "application/json"},
            max_bytes=1000,
        )
        self.assertEqual(response.body, b"done")
        self.assertEqual(transport.requests[1].method, "GET")
        self.assertIsNone(transport.requests[1].data)
        self.assertNotIn("Content-Type", transport.requests[1].headers)

    def test_size_limit_and_retry_behaviour(self):
        transport, client = _client(lambda request: _response(body=b"0123456789A"))
        with self.assertRaises(supply.DownloadTooLarge):
            client.request("GET", "https://a.example/x", max_bytes=10)

        transport, client = _client(lambda request: _response(headers={"Content-Length": "11"}, body=b""))
        with self.assertRaises(supply.DownloadTooLarge):
            client.request("GET", "https://a.example/x", max_bytes=10)

        sleeps = []

        def rate_limited(request):
            if len(transport.requests) == 1:
                return _response(429, headers={"Retry-After": "2"})
            return _response(body=b"ok")

        transport, client = _client(rate_limited, sleep=sleeps.append)
        response = client.request("GET", "https://a.example/x", max_bytes=100, retries=1)
        self.assertEqual(response.body, b"ok")
        self.assertEqual(sleeps, [2.0])

        transport, client = _client(
            lambda request: _response(429, headers={"Retry-After": "99"}),
            sleep=sleeps.append,
            max_retry_after=30,
        )
        with self.assertRaises(supply.RateLimitError):
            client.request("GET", "https://a.example/x", max_bytes=100, retries=1)
        self.assertEqual(sleeps, [2.0])

        def flaky(request):
            if len(transport.requests) == 1:
                raise TimeoutError("timed out")
            return _response(body=b"ok")

        transport, client = _client(flaky)
        self.assertEqual(client.request("GET", "https://a.example/x", max_bytes=100, retries=1).body, b"ok")
        self.assertEqual(len(transport.requests), 2)

        transport, client = _client(flaky)
        with self.assertRaises(supply.HttpTimeout):
            client.request("GET", "https://a.example/x", max_bytes=100, retries=0)

    def test_redacts_secret_values_and_bearer_tokens(self):
        text = supply.redact_secrets(
            "Bearer abc.def https://x?key=GEMINIKEY and SECRETVALUE plus key2",
            env={"GEMINI_API_KEY": "GEMINIKEY", "OPENAI_API_KEY": "SECRETVALUE"},
            extra=["key2"],
        )
        self.assertNotIn("abc.def", text)
        self.assertNotIn("GEMINIKEY", text)
        self.assertNotIn("SECRETVALUE", text)
        self.assertNotIn("key2", text)
        self.assertIn("[REDACTED]", text)


class CommonsProviderTests(unittest.TestCase):
    def test_search_filters_restricted_and_matches_orientation(self):
        def handler(request):
            parsed = urllib.parse.urlsplit(request.url)
            params = urllib.parse.parse_qs(parsed.query)
            self.assertEqual(params["gsrsearch"], ["cat"])
            self.assertEqual(params["gsrnamespace"], ["6"])
            self.assertEqual(params["format"], ["json"])
            self.assertEqual(params["maxlag"], ["5"])
            self.assertIn("deckkit/", request.headers.get("User-Agent", ""))
            return _response(json_data=COMMONS_PAYLOAD, url=request.url)

        transport, client = _client(handler)
        result = supply.search_images(
            "commons",
            "cat",
            limit=5,
            orientation="landscape",
            min_width=800,
            client=client,
            env={},
        )
        self.assertEqual([c.id for c in result.candidates], ["1"])
        candidate = result.candidates[0]
        self.assertEqual(candidate.title, "Cat.jpg")
        self.assertEqual(candidate.creator, "Alice")
        self.assertEqual(candidate.license, "CC BY-SA 4.0")
        self.assertEqual(candidate.license_url, "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertEqual(candidate.landing_url, "https://commons.wikimedia.org/wiki/File:Cat.jpg")
        self.assertEqual(candidate.attribution, "Cat by Alice")
        self.assertEqual(candidate.to_dict()["provider"], "commons")

        transport, client = _client(handler)
        square = supply.search_images(
            "commons", "cat", limit=5, orientation="square", min_width=800, client=client, env={}
        )
        self.assertEqual([c.id for c in square.candidates], ["4"])

        transport, client = _client(handler)
        limited = supply.search_images("commons", "cat", limit=1, client=client, env={})
        self.assertEqual([c.id for c in limited.candidates], ["1"])

    def test_commons_license_url_derivation(self):
        self.assertEqual(
            supply._commons_license_url("", "CC BY 4.0"),
            "https://creativecommons.org/licenses/by/4.0/",
        )
        self.assertEqual(supply._commons_license_url("", "CC0"), supply._COMMONS_LICENSE_URLS["cc0"])
        self.assertEqual(supply._commons_license_url("", "Public domain"), supply._COMMONS_LICENSE_URLS["pd"])
        self.assertEqual(supply._commons_license_url("", "Unknown"), "")
        self.assertFalse(supply.license_allowed("CC BY-NC 4.0", ""))
        self.assertFalse(supply.license_allowed("CC BY-ND 4.0", ""))
        self.assertFalse(supply.license_allowed("All rights reserved", ""))
        self.assertTrue(supply.license_allowed("CC BY-SA 4.0", ""))
        self.assertTrue(supply.license_allowed("CC0", ""))

    def test_fetch_commons_by_title_and_pageid_and_missing(self):
        def handler(request):
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(request.url).query)
            if "pageids" in params:
                page = COMMONS_PAYLOAD["query"]["pages"]["1"]
                return _response(json_data={"query": {"pages": {"1": page}}}, url=request.url)
            if params.get("titles") == ["File:Missing.jpg"]:
                return _response(
                    json_data={"query": {"pages": {"-1": {"title": "File:Missing.jpg", "missing": ""}}}},
                    url=request.url,
                )
            if params.get("titles") == ["File:Restricted.jpg"]:
                page = COMMONS_PAYLOAD["query"]["pages"]["2"]
                return _response(json_data={"query": {"pages": {"2": page}}}, url=request.url)
            page = COMMONS_PAYLOAD["query"]["pages"]["1"]
            return _response(json_data={"query": {"pages": {"1": page}}}, url=request.url)

        _transport, client = _client(handler)
        candidate = supply.fetch_image_metadata("commons", "1", client=client, env={})
        self.assertEqual(candidate.id, "1")
        self.assertEqual(candidate.download_url, "https://upload.example.org/cat.jpg")
        self.assertEqual(candidate.width, 1600)

        with self.assertRaises(supply.ProviderError):
            supply.fetch_image_metadata("commons", "Missing.jpg", client=client, env={})
        with self.assertRaises(supply.ProviderError):
            supply.fetch_image_metadata("commons", "Restricted.jpg", client=client, env={})

    def test_fetch_rejects_unsupported_or_url_ids(self):
        _transport, client = _client(lambda request: _response(json_data={}))
        with self.assertRaises(supply.UsageError):
            supply.fetch_image_metadata("commons", "https://example.com/x", client=client, env={})
        with self.assertRaises(supply.UsageError):
            supply.fetch_image_metadata("flickr", "x", client=client, env={})


OPENVERSE_RESULTS = {
    "results": [
        {
            "id": "ov-1",
            "title": "Forest",
            "creator": "Dana",
            "license": "by-sa",
            "license_version": "4.0",
            "foreign_landing_url": "https://example.org/forest",
            "url": "https://cdn.example.org/forest.jpg",
            "width": 1200,
            "height": 800,
            "attribution": "Forest by Dana (CC BY-SA 4.0)",
        },
        {
            "id": "ov-2",
            "title": "Restricted",
            "creator": "Eve",
            "license": "by-nc",
            "license_version": "4.0",
            "foreign_landing_url": "https://example.org/r",
            "url": "https://cdn.example.org/r.jpg",
            "width": 1200,
            "height": 800,
        },
        {
            "id": "ov-3",
            "title": "Zero",
            "creator": "Frank",
            "license": "cc0",
            "license_version": "1.0",
            "foreign_landing_url": "https://example.org/z",
            "url": "https://cdn.example.org/z.jpg",
            "width": 800,
            "height": 800,
        },
    ]
}


class OpenverseProviderTests(unittest.TestCase):
    def test_authenticated_search_and_filters(self):
        def handler(request):
            if request.url == supply.OPENVERSE_TOKEN_URL:
                self.assertEqual(request.method, "POST")
                form = urllib.parse.parse_qs(request.data.decode("utf-8"))
                self.assertEqual(form["grant_type"], ["client_credentials"])
                self.assertEqual(form["client_id"], ["cid"])
                self.assertEqual(form["client_secret"], ["secret"])
                return _response(json_data={"access_token": "tok-abc"})
            parsed = urllib.parse.urlsplit(request.url)
            self.assertTrue(request.url.startswith(supply.OPENVERSE_IMAGES_URL))
            params = urllib.parse.parse_qs(parsed.query)
            self.assertEqual(params["q"], ["forest"])
            self.assertEqual(params["page_size"], ["5"])
            self.assertEqual(params["license_type"], ["commercial"])
            self.assertEqual(request.headers.get("Authorization"), "Bearer tok-abc")
            return _response(json_data=OPENVERSE_RESULTS, url=request.url)

        transport, client = _client(handler)
        result = supply.search_images(
            "openverse",
            "forest",
            limit=5,
            orientation="landscape",
            client=client,
            env={"OPENVERSE_CLIENT_ID": "cid", "OPENVERSE_CLIENT_SECRET": "secret"},
        )
        self.assertEqual([c.id for c in result.candidates], ["ov-1"])
        self.assertEqual(len(transport.requests), 2)
        candidate = result.candidates[0]
        self.assertEqual(candidate.license, "CC BY-SA 4.0")
        self.assertEqual(candidate.license_url, "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertEqual(result.warnings, [])

    def test_anonymous_search_warns_and_all_license_type_param(self):
        def handler(request):
            self.assertNotIn("Authorization", request.headers)
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(request.url).query)
            self.assertEqual(params["license_type"], ["all"])
            return _response(json_data=OPENVERSE_RESULTS, url=request.url)

        transport, client = _client(handler)
        result = supply.search_images(
            "openverse", "forest", limit=10, license_type="all", client=client, env={}
        )
        self.assertTrue(result.warnings)
        self.assertEqual([c.id for c in result.candidates], ["ov-1", "ov-3"])
        self.assertEqual(len(transport.requests), 1)

    def test_openverse_credentials_validation_and_error_redaction(self):
        _transport, client = _client(lambda request: _response(json_data={}))
        with self.assertRaises(supply.UsageError) as ctx:
            supply.search_images("openverse", "x", client=client, env={"OPENVERSE_CLIENT_ID": "only"})
        self.assertEqual(ctx.exception.code, "openverse-credentials")

        def handler(request):
            return _response(401, json_data={"detail": "bad secret super-secret-value"})

        transport, client = _client(handler)
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.search_images(
                "openverse",
                "x",
                client=client,
                env={"OPENVERSE_CLIENT_ID": "cid", "OPENVERSE_CLIENT_SECRET": "super-secret-value"},
            )
        self.assertNotIn("super-secret-value", str(ctx.exception))
        self.assertIn("[REDACTED]", str(ctx.exception))

    def test_fetch_openverse_candidate(self):
        def handler(request):
            if request.url == supply.OPENVERSE_TOKEN_URL:
                return _response(json_data={"access_token": "tok"})
            self.assertTrue(request.url.endswith("/ov-1/"))
            return _response(json_data=OPENVERSE_RESULTS["results"][0], url=request.url)

        _transport, client = _client(handler)
        candidate = supply.fetch_image_metadata(
            "openverse",
            "ov-1",
            client=client,
            env={"OPENVERSE_CLIENT_ID": "cid", "OPENVERSE_CLIENT_SECRET": "secret"},
        )
        self.assertEqual(candidate.id, "ov-1")
        self.assertEqual(candidate.creator, "Dana")


class DownloadTests(unittest.TestCase):
    def test_download_validates_and_parses_image(self):
        png = _png_bytes()
        transport, client = _client(lambda request: _response(body=png))
        data = supply.download_image(
            "https://cdn.example.com/a.png", client=client, max_bytes=100000, env={}
        )
        self.assertEqual(data, png)
        self.assertEqual(len(transport.requests), 1)

    def test_download_rejects_invalid_image_http_error_and_oversize(self):
        _transport, client = _client(lambda request: _response(body=b"not an image"))
        with self.assertRaises(supply.SupplyError) as ctx:
            supply.download_image("https://cdn.example.com/a.png", client=client, max_bytes=100000, env={})
        self.assertEqual(ctx.exception.code, "invalid-image")
        self.assertEqual(ctx.exception.exit_code, 1)

        _transport, client = _client(lambda request: _response(404, body=b"missing"))
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.download_image("https://cdn.example.com/a.png", client=client, max_bytes=100000, env={})
        self.assertEqual(ctx.exception.code, "download-failed")

        _transport, client = _client(lambda request: _response(body=_png_bytes()))
        with self.assertRaises(supply.DownloadTooLarge):
            supply.download_image("https://cdn.example.com/a.png", client=client, max_bytes=10, env={})

    def test_download_rejects_private_url_without_transport_call(self):
        transport, client = _client(lambda request: _response(body=_png_bytes()))
        with self.assertRaises(supply.UnsafeUrlError):
            supply.download_image("https://127.0.0.1/a.png", client=client, max_bytes=100000, env={})
        self.assertEqual(transport.requests, [])


class FakeRunner:
    def __init__(self, data=None, *, returncode=0, stderr="", stdout="", exception=None, filename="result.png"):
        self.data = _png_bytes() if data is None else data
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout
        self.exception = exception
        self.filename = filename
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if self.exception is not None:
            raise self.exception
        for arg in command:
            if arg.startswith("--download="):
                directory = Path(arg.split("=", 1)[1])
                directory.mkdir(parents=True, exist_ok=True)
                (directory / self.filename).write_bytes(self.data)
        return SimpleNamespace(returncode=self.returncode, stdout=self.stdout, stderr=self.stderr)


class InferenceGenerationTests(unittest.TestCase):
    def test_inference_cli_success_and_command_shape(self):
        runner = FakeRunner()
        which_calls = []

        def which(name):
            which_calls.append(name)
            return "/usr/local/bin/belt" if name == "belt" else None

        result = supply.generate_image(
            "inference",
            "a red fox in snow",
            model="bfl/flux-dev",
            aspect_ratio="16:9",
            timeout_sec=123.0,
            env={"INFERENCE_API_KEY": "inference-secret"},
            workspace_root="/tmp",
            runner=runner,
            which=which,
        )
        self.assertEqual(result.provider, "inference")
        self.assertEqual(result.model, "bfl/flux-dev")
        self.assertEqual(result.data, _png_bytes())
        self.assertEqual(result.license, "Provider Terms")
        self.assertEqual(result.license_url, "https://inference.sh/terms")
        self.assertEqual(which_calls, ["belt"])
        command, kwargs = runner.calls[0]
        self.assertEqual(command[:5], ["/usr/local/bin/belt", "app", "run", "bfl/flux-dev", "--input"])
        payload = json.loads(command[5])
        self.assertEqual(payload, {"prompt": "a red fox in snow", "aspect_ratio": "16:9"})
        self.assertIn("--json", command)
        self.assertTrue(any(arg.startswith("--download=") for arg in command))
        self.assertEqual(kwargs["env"]["INFERENCE_API_KEY"], "inference-secret")
        self.assertEqual(kwargs["env"]["BELT_NON_INTERACTIVE"], "1")
        self.assertEqual(kwargs["timeout"], 123.0)
        self.assertEqual(kwargs["cwd"], "/tmp")
        self.assertFalse(kwargs["check"])

    def test_inference_falls_back_to_infsh_cli(self):
        runner = FakeRunner()
        result = supply.generate_image(
            "inference",
            "fox",
            env={"INFERENCE_API_KEY": "k"},
            runner=runner,
            which=lambda name: "/usr/bin/infsh" if name == "infsh" else None,
        )
        self.assertEqual(result.model, supply.DEFAULT_GENERATION_MODELS["inference"])
        self.assertEqual(runner.calls[0][0][0], "/usr/bin/infsh")

    def test_inference_errors_are_clear_and_redacted(self):
        with self.assertRaises(supply.UsageError) as ctx:
            supply.generate_image("inference", "fox", env={}, runner=FakeRunner())
        self.assertEqual(ctx.exception.code, "missing-credentials")

        with self.assertRaises(supply.RuntimeUnavailableError) as ctx:
            supply.generate_image(
                "inference",
                "fox",
                env={"INFERENCE_API_KEY": "k"},
                runner=FakeRunner(),
                which=lambda name: None,
            )
        self.assertEqual(ctx.exception.code, "missing-cli")

        runner = FakeRunner(returncode=1, stderr="auth failed for inference-secret")
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.generate_image(
                "inference",
                "fox",
                env={"INFERENCE_API_KEY": "inference-secret"},
                runner=runner,
                which=lambda name: "/usr/local/bin/belt",
            )
        self.assertEqual(ctx.exception.code, "generation-failed")
        self.assertNotIn("inference-secret", str(ctx.exception))
        self.assertIn("[REDACTED]", str(ctx.exception))

        timeout = FakeRunner(exception=subprocess.TimeoutExpired(["belt"], 1))
        with self.assertRaises(supply.SupplyError) as ctx:
            supply.generate_image(
                "inference",
                "fox",
                env={"INFERENCE_API_KEY": "k"},
                runner=timeout,
                which=lambda name: "/usr/local/bin/belt",
            )
        self.assertEqual(ctx.exception.code, "timeout")
        self.assertEqual(ctx.exception.exit_code, 1)

        empty = FakeRunner(data=b"not an image")
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.generate_image(
                "inference",
                "fox",
                env={"INFERENCE_API_KEY": "k"},
                runner=empty,
                which=lambda name: "/usr/local/bin/belt",
            )
        self.assertEqual(ctx.exception.code, "generation-failed")


class HostedGenerationTests(unittest.TestCase):
    def test_openai_base64_generation_and_error_redaction(self):
        png = _png_bytes()

        def handler(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url, supply.OPENAI_IMAGES_URL)
            self.assertEqual(request.headers.get("Authorization"), "Bearer sk-openai-secret")
            payload = json.loads(request.data.decode("utf-8"))
            self.assertEqual(payload["prompt"], "a glass bottle")
            self.assertEqual(payload["size"], "1536x864")
            return _response(json_data={"data": [{"b64_json": base64.b64encode(png).decode()}]})

        transport, client = _client(handler)
        result = supply.generate_image(
            "openai",
            "a glass bottle",
            aspect_ratio="16:9",
            env={"OPENAI_API_KEY": "sk-openai-secret"},
            client=client,
        )
        self.assertEqual(result.provider, "openai")
        self.assertEqual(result.model, supply.DEFAULT_GENERATION_MODELS["openai"])
        self.assertEqual(result.data, png)
        self.assertEqual(result.license_url, "https://openai.com/policies/service-terms/")
        self.assertEqual(len(transport.requests), 1)

        with self.assertRaises(supply.UsageError) as ctx:
            supply.generate_image("openai", "x", env={}, client=client)
        self.assertEqual(ctx.exception.code, "missing-credentials")

        transport, client = _client(
            lambda request: _response(
                401, json_data={"error": {"message": "Incorrect API key: sk-openai-secret"}}
            )
        )
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.generate_image(
                "openai", "x", env={"OPENAI_API_KEY": "sk-openai-secret"}, client=client
            )
        self.assertNotIn("sk-openai-secret", str(ctx.exception))
        self.assertIn("[REDACTED]", str(ctx.exception))

        transport, client = _client(lambda request: _response(json_data={"data": []}))
        with self.assertRaises(supply.ProviderError):
            supply.generate_image(
                "openai", "x", env={"OPENAI_API_KEY": "sk-openai-secret"}, client=client
            )

        for ratio in ("16:9", "1:1", "3:4", "9:16"):
            size = supply._openai_size_for_ratio(ratio)
            width, height = (int(part) for part in size.split("x"))
            self.assertTrue(512 <= width <= 1536 and 512 <= height <= 1536)
        with self.assertRaises(supply.UsageError):
            supply._openai_size_for_ratio("wide")

    def test_openai_total_timeout_covers_url_download(self):
        png = _png_bytes()
        now = [100.0]
        timeouts = []

        def handler(request):
            timeouts.append(request.timeout)
            if request.method == "POST":
                now[0] = 108.0
                return _response(json_data={"data": [{"url": "https://cdn.example.com/generated.png"}]})
            self.assertEqual(request.url, "https://cdn.example.com/generated.png")
            return _response(body=png, url=request.url)

        transport, client = _client(handler)
        result = supply.generate_image(
            "openai",
            "a glass bottle",
            timeout_sec=10.0,
            env={"OPENAI_API_KEY": "sk-test"},
            client=client,
            clock=lambda: now[0],
        )
        self.assertEqual(result.data, png)
        self.assertEqual(len(transport.requests), 2)
        self.assertAlmostEqual(timeouts[0], 10.0)
        self.assertAlmostEqual(timeouts[1], 2.0)

        now = [100.0]
        calls = []

        def expired_handler(request):
            calls.append(request.method)
            now[0] = 111.0
            return _response(json_data={"data": [{"url": "https://cdn.example.com/generated.png"}]})

        transport, client = _client(expired_handler)
        with self.assertRaises(supply.SupplyError) as ctx:
            supply.generate_image(
                "openai",
                "a glass bottle",
                timeout_sec=10.0,
                env={"OPENAI_API_KEY": "sk-test"},
                client=client,
                clock=lambda: now[0],
            )
        self.assertEqual(ctx.exception.code, "timeout")
        self.assertEqual(ctx.exception.exit_code, 1)
        self.assertEqual(calls, ["POST"])

    def test_gemini_inline_data_generation(self):
        png = _png_bytes()

        def handler(request):
            self.assertEqual(request.method, "POST")
            self.assertIn("gemini-test-model:generateContent", request.url)
            self.assertEqual(request.headers.get("x-goog-api-key"), "gem-key")
            payload = json.loads(request.data.decode("utf-8"))
            self.assertEqual(payload["contents"][0]["parts"][0]["text"], "a mountain")
            self.assertEqual(payload["generationConfig"]["responseModalities"], ["IMAGE"])
            self.assertEqual(payload["generationConfig"]["imageConfig"], {"aspectRatio": "4:3"})
            return _response(
                json_data={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"text": "ignored"},
                                    {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(png).decode()}},
                                ]
                            }
                        }
                    ]
                }
            )

        transport, client = _client(handler)
        result = supply.generate_image(
            "gemini",
            "a mountain",
            model="gemini-test-model",
            aspect_ratio="4:3",
            env={"GEMINI_API_KEY": "gem-key"},
            client=client,
        )
        self.assertEqual(result.provider, "gemini")
        self.assertEqual(result.model, "gemini-test-model")
        self.assertEqual(result.data, png)
        self.assertEqual(result.license_url, "https://ai.google.dev/gemini-api/terms")
        self.assertEqual(len(transport.requests), 1)

        with self.assertRaises(supply.UsageError):
            supply.generate_image("gemini", "x", env={}, client=client)

        # GOOGLE_API_KEY is accepted as an alias.
        transport, client = _client(handler)
        supply.generate_image(
            "gemini", "a mountain", model="gemini-test-model", aspect_ratio="4:3",
            env={"GOOGLE_API_KEY": "gem-key"}, client=client,
        )

        transport, client = _client(lambda request: _response(json_data={"candidates": []}))
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.generate_image(
                "gemini", "x", env={"GEMINI_API_KEY": "gem-key"}, client=client
            )
        self.assertEqual(ctx.exception.code, "provider-error")

        transport, client = _client(
            lambda request: _response(400, json_data={"error": {"message": "bad key gem-key"}})
        )
        with self.assertRaises(supply.ProviderError) as ctx:
            supply.generate_image(
                "gemini", "x", env={"GEMINI_API_KEY": "gem-key"}, client=client
            )
        self.assertNotIn("gem-key", str(ctx.exception))
        self.assertIn("[REDACTED]", str(ctx.exception))

    def test_generation_input_validation(self):
        with self.assertRaises(supply.UsageError):
            supply.generate_image("unknown", "x", env={})
        with self.assertRaises(supply.UsageError):
            supply.generate_image("openai", "   ", env={"OPENAI_API_KEY": "k"})
        with self.assertRaises(supply.UsageError):
            supply.generate_image("openai", "x" * 2001, env={"OPENAI_API_KEY": "k"})
        with self.assertRaises(supply.UsageError):
            supply.generate_image("openai", "x", aspect_ratio="bad", env={"OPENAI_API_KEY": "k"})
        with self.assertRaises(supply.UsageError):
            supply.generate_image("openai", "x", timeout_sec=0, env={"OPENAI_API_KEY": "k"})


if __name__ == "__main__":
    unittest.main()
