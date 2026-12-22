"""联网图片 provider、HTTPS 下载与生成适配器。

该模块只由 `deckkit image` 延迟导入；check/build/render 不得导入它。
"""

from __future__ import annotations

import base64
import binascii
import email.utils
import html
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .images import ImageError, inspect_image
from .model import DEFAULT_IMAGE_USER_AGENT

INFERENCE_API_URL = "https://inference.sh"
OPENAI_IMAGES_URL = "https://api.openai.com/v1/images/generations"
OPENVERSE_TOKEN_URL = "https://api.openverse.org/v1/auth_tokens/token/"
OPENVERSE_IMAGES_URL = "https://api.openverse.org/v1/images/"
OPENVERSE_ANONYMOUS_WARNING = (
    "Openverse 正在使用匿名访问，限额较低；建议设置 OPENVERSE_CLIENT_ID 与 OPENVERSE_CLIENT_SECRET"
)
COMMONS_API_URL = "https://commons.wikimedia.org/w/api.php"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

DEFAULT_GENERATION_MODELS = {
    "inference": "bfl/flux-3-1-image",
    "openai": "gpt-image-2.6-flare",
    "gemini": "gemini-3.1-flash-image",
}
GENERATION_LICENSE_INFO = {
    "inference": ("Provider Terms", "https://inference.sh/terms"),
    "openai": ("OpenAI Terms", "https://openai.com/policies/service-terms/"),
    "gemini": ("Gemini API Terms", "https://ai.google.dev/gemini-api/terms"),
}
SECRET_ENV_KEYS = (
    "INFERENCE_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OPENVERSE_CLIENT_ID",
    "OPENVERSE_CLIENT_SECRET",
)

_PRIVATE_NETWORKS = tuple(
    ipaddress.ip_network(value)
    for value in (
        "0.0.0.0/8",
        "10.0.0.0/8",
        "100.64.0.0/10",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
        "192.0.0.0/24",
        "192.168.0.0/16",
        "198.18.0.0/15",
        "224.0.0.0/4",
        "240.0.0.0/4",
        "255.255.255.255/32",
        "::/128",
        "::1/128",
        "fc00::/7",
        "fe80::/10",
        "ff00::/8",
    )
)
_RESTRICTED_LICENSE_RE = re.compile(
    r"(?<![a-z0-9])(?:by-)?(?:nc|nd)(?![a-z0-9])|non-?commercial|no-?deriv|fair use|all rights reserved",
    re.IGNORECASE,
)


class SupplyError(Exception):
    """联网、provider、下载或生成失败。"""

    def __init__(self, code: str, message: str, exit_code: int = 1):
        self.code = code
        self.message = message
        self.exit_code = exit_code
        super().__init__(message)


class UsageError(SupplyError):
    """用法错误、缺少配置或缺少凭据。"""

    def __init__(self, code: str, message: str):
        super().__init__(code, message, 2)


class NetworkError(SupplyError):
    pass


class HttpTimeout(NetworkError):
    pass


class RuntimeUnavailableError(UsageError):
    pass


class UnsafeUrlError(SupplyError):
    pass


class DownloadTooLarge(SupplyError):
    pass


class ProviderError(SupplyError):
    pass


class RateLimitError(ProviderError):
    pass


def redact_secrets(text: str, env: Mapping[str, str] | None = None, extra: Sequence[str] = ()) -> str:
    """移除文本中出现的凭据值，防止进入 stderr、JSON 或异常信息。"""
    if not isinstance(text, str):
        text = str(text)
    env_map = os.environ if env is None else env
    values: list[str] = []
    for key in SECRET_ENV_KEYS:
        value = env_map.get(key)
        if isinstance(value, str) and len(value) >= 3:
            values.append(value)
    for value in extra:
        if isinstance(value, str) and len(value) >= 3:
            values.append(value)
    for secret in sorted(set(values), key=len, reverse=True):
        text = text.replace(secret, "[REDACTED]")
    text = re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=\-]+", r"\1[REDACTED]", text)
    text = re.sub(r"(?i)(x-goog-api-key['\"]?\s*[:=]\s*['\"]?)[^\s'\"},]+", r"\1[REDACTED]", text)
    return text


@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: dict[str, str]
    data: bytes | None
    timeout: float
    max_bytes: int


@dataclass(frozen=True)
class HttpResponse:
    status: int
    headers: dict[str, str]
    body: bytes
    url: str


def _header(headers: Mapping[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if str(key).lower() == target:
            return str(value)
    return None


def _default_resolver(host: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise NetworkError("network-error", f"无法解析主机名：{host}") from exc
    return sorted({str(info[4][0]) for info in infos})


def _is_blocked_ip(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if (
        address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_unspecified
        or address.is_reserved
    ):
        return True
    return any(address in network for network in _PRIVATE_NETWORKS if network.version == address.version)


def validate_public_https_url(url: str, resolver: Callable[[str], list[str]] | None = None) -> None:
    """只允许 HTTPS，并拒绝 localhost、私有、回环与链路本地目标。"""
    if not isinstance(url, str) or not url.strip():
        raise UnsafeUrlError("unsafe-url", "缺少图片 URL")
    if any(ord(char) < 32 for char in url) or len(url) > 4096:
        raise UnsafeUrlError("unsafe-url", "URL 包含非法字符或过长")
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise UnsafeUrlError("unsafe-url", f"URL 无法解析：{exc}") from None
    if parsed.scheme.lower() != "https":
        raise UnsafeUrlError("unsafe-url", "只允许 HTTPS 地址")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("unsafe-url", "URL 不得包含用户名或密码")
    host = parsed.hostname
    if not host:
        raise UnsafeUrlError("unsafe-url", "URL 缺少主机名")
    if port is not None and not (1 <= port <= 65535):
        raise UnsafeUrlError("unsafe-url", "URL 端口无效")
    host_lower = host.rstrip(".").lower()
    if host_lower in {"localhost", "ip6-localhost", "ip6-loopback"} or host_lower.endswith(
        (".localhost", ".local", ".internal")
    ):
        raise UnsafeUrlError("unsafe-url", f"拒绝访问本机或内网主机：{host}")
    try:
        literal = ipaddress.ip_address(host_lower.strip("[]"))
    except ValueError:
        literal = None
    if literal is not None:
        if _is_blocked_ip(literal):
            raise UnsafeUrlError("unsafe-url", f"拒绝访问私有、回环或链路本地地址：{host}")
        return
    if resolver is None:
        return
    try:
        addresses = resolver(host_lower)
    except SupplyError:
        raise
    except OSError as exc:
        raise NetworkError("network-error", f"无法解析主机名：{host}") from exc
    if not addresses:
        raise NetworkError("network-error", f"无法解析主机名：{host}")
    for value in addresses:
        try:
            address = ipaddress.ip_address(str(value))
        except ValueError:
            raise NetworkError("network-error", f"域名解析结果无效：{host}") from None
        if _is_blocked_ip(address):
            raise UnsafeUrlError("unsafe-url", f"域名 {host} 解析到私有、回环或链路本地地址")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


_REAL_OPENER = urllib.request.build_opener(_NoRedirect)


def _urllib_transport(request: HttpRequest) -> HttpResponse:
    http_request = urllib.request.Request(request.url, data=request.data, method=request.method, headers=request.headers)
    try:
        with _REAL_OPENER.open(http_request, timeout=request.timeout) as response:
            body = response.read(request.max_bytes + 1)
            headers = {str(key).lower(): str(value) for key, value in response.headers.items()}
            return HttpResponse(int(response.status), headers, body, response.geturl())
    except urllib.error.HTTPError as exc:
        headers = {str(key).lower(): str(value) for key, value in (exc.headers or {}).items()}
        try:
            body = exc.read(request.max_bytes + 1)
        except OSError:
            body = b""
        return HttpResponse(int(exc.code), headers, body, request.url)
    except (socket.timeout, TimeoutError) as exc:
        raise HttpTimeout("timeout", f"请求超时（{request.timeout:g} 秒）") from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (socket.timeout, TimeoutError)):
            raise HttpTimeout("timeout", f"请求超时（{request.timeout:g} 秒）") from exc
        raise NetworkError("network-error", f"网络请求失败：{exc.reason}") from exc
    except OSError as exc:
        raise NetworkError("network-error", f"网络请求失败：{exc}") from exc


def _retry_after_seconds(headers: Mapping[str, str]) -> float | None:
    value = _header(headers, "retry-after")
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        parsed = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    return max(0.0, parsed.timestamp() - time.time())


class HttpClient:
    """带 URL 安全校验、手动手动重定向、大小限制与有限重试的 HTTP 客户端。"""

    def __init__(
        self,
        *,
        transport: Callable[[HttpRequest], HttpResponse] | None = None,
        resolver: Callable[[str], list[str]] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_redirects: int = 5,
        max_retry_after: float = 30.0,
    ):
        if transport is None:
            self.transport = _urllib_transport
            self.resolver: Callable[[str], list[str]] | None = resolver or _default_resolver
        else:
            self.transport = transport
            self.resolver = resolver
        self.sleep = sleep
        self.max_redirects = max_redirects
        self.max_retry_after = max_retry_after

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        data: bytes | None = None,
        timeout: float = 30.0,
        max_bytes: int = 20 * 1024 * 1024,
        retries: int = 0,
    ) -> HttpResponse:
        current_method = method.upper()
        current_url = url
        current_headers = {str(key): str(value) for key, value in (headers or {}).items()}
        current_data = data
        redirects = 0
        attempts = 0
        while True:
            validate_public_https_url(current_url, self.resolver)
            request = HttpRequest(
                current_method,
                current_url,
                dict(current_headers),
                current_data,
                float(timeout),
                int(max_bytes),
            )
            try:
                response = self.transport(request)
            except (NetworkError, HttpTimeout) as exc:
                if attempts < retries:
                    attempts += 1
                    continue
                raise exc
            except SupplyError:
                raise
            except (TimeoutError, socket.timeout) as exc:
                if attempts < retries:
                    attempts += 1
                    continue
                raise HttpTimeout("timeout", f"请求超时（{timeout:g} 秒）") from exc
            except OSError as exc:
                if attempts < retries:
                    attempts += 1
                    continue
                raise NetworkError("network-error", f"网络请求失败：{exc}") from exc

            body = response.body or b""
            content_length = _header(response.headers, "content-length")
            if content_length is not None:
                try:
                    declared = int(content_length.strip())
                except ValueError:
                    declared = None
                if declared is not None and declared > max_bytes:
                    raise DownloadTooLarge("download-too-large", f"下载内容超过大小上限（{max_bytes} 字节）")
            if len(body) > max_bytes:
                raise DownloadTooLarge("download-too-large", f"下载内容超过大小上限（{max_bytes} 字节）")

            status = int(response.status)
            if status in {301, 302, 303, 307, 308}:
                location = _header(response.headers, "location")
                if not location:
                    raise NetworkError("network-error", "重定向响应缺少 Location")
                redirects += 1
                if redirects > self.max_redirects:
                    raise NetworkError("network-error", f"重定向次数超过上限（{self.max_redirects}）")
                new_url = urllib.parse.urljoin(current_url, location)
                old_host = (urllib.parse.urlsplit(current_url).hostname or "").lower()
                new_host = (urllib.parse.urlsplit(new_url).hostname or "").lower()
                if new_host != old_host:
                    for name in list(current_headers):
                        if name.lower() in {"authorization", "cookie", "x-goog-api-key"}:
                            current_headers.pop(name, None)
                if status == 303 or (status in {301, 302} and current_method == "POST"):
                    current_method = "GET"
                    current_data = None
                    for name in list(current_headers):
                        if name.lower() in {"content-type", "content-length"}:
                            current_headers.pop(name, None)
                current_url = new_url
                continue

            if status == 429:
                if attempts < retries:
                    delay = _retry_after_seconds(response.headers)
                    if delay is None:
                        delay = 1.0
                    if delay > self.max_retry_after:
                        raise RateLimitError(
                            "rate-limited",
                            f"请求被限流，Retry-After={delay:g} 秒超过等待上限",
                        )
                    self.sleep(delay)
                    attempts += 1
                    continue
                return response
            if 500 <= status < 600 and attempts < retries:
                attempts += 1
                continue
            return response


@dataclass(frozen=True)
class Candidate:
    id: str
    provider: str
    title: str
    creator: str
    license: str
    license_url: str
    width: int | None
    height: int | None
    landing_url: str
    download_url: str
    attribution: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "provider": self.provider,
            "title": self.title,
            "creator": self.creator,
            "license": self.license,
            "license_url": self.license_url,
            "width": self.width,
            "height": self.height,
            "landing_url": self.landing_url,
            "download_url": self.download_url,
            "attribution": self.attribution,
        }


@dataclass(frozen=True)
class SearchResult:
    candidates: list[Candidate]
    warnings: list[str]


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    model: str
    data: bytes
    license: str
    license_url: str


def license_allowed(license_text: str, license_url: str) -> bool:
    if not isinstance(license_text, str) or not license_text.strip():
        return False
    combined = f"{license_text} {license_url or ''}"
    return _RESTRICTED_LICENSE_RE.search(combined) is None


def _matches_filters(
    candidate: Candidate,
    *,
    orientation: str | None,
    min_width: int,
    limit: int,
) -> bool:
    if not license_allowed(candidate.license, candidate.license_url):
        return False
    width = candidate.width
    height = candidate.height
    if min_width > 0 and (width is None or width < min_width):
        return False
    if orientation is not None:
        if width is None or height is None or width <= 0 or height <= 0:
            return False
        ratio = width / float(height)
        if orientation == "landscape" and ratio <= 1.05:
            return False
        if orientation == "portrait" and ratio >= 0.95:
            return False
        if orientation == "square" and not (0.9 <= ratio <= 1.1):
            return False
    return True


def _strip_html(value: Any) -> str:
    if value is None:
        return ""
    text = re.sub(r"<[^>]*>", " ", str(value))
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _error_detail(response: HttpResponse, env: Mapping[str, str] | None, extras: Sequence[str] = ()) -> str:
    raw = response.body or b""
    text = ""
    if raw:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw[:200].decode("utf-8", errors="replace")
    detail = ""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        parsed = None
    if isinstance(parsed, dict):
        if isinstance(parsed.get("error"), dict):
            error = parsed["error"]
            detail = str(error.get("message") or error.get("code") or "")
        elif isinstance(parsed.get("error"), str):
            detail = parsed["error"]
        elif isinstance(parsed.get("detail"), str):
            detail = parsed["detail"]
        elif isinstance(parsed.get("message"), str):
            detail = parsed["message"]
    if not detail:
        detail = text
    detail = re.sub(r"\s+", " ", detail).strip()[:200]
    return redact_secrets(detail, env, extras)


def _http_failure(provider: str, response: HttpResponse, env: Mapping[str, str] | None, extras: Sequence[str] = ()) -> SupplyError:
    detail = _error_detail(response, env, extras)
    if response.status == 429:
        message = f"{provider} 请求被限流（HTTP 429）"
        if detail:
            message += f"：{detail}"
        return RateLimitError("rate-limited", message)
    message = f"{provider} 请求失败（HTTP {response.status}）"
    if detail:
        message += f"：{detail}"
    return ProviderError("provider-error", message)


def _redacted_call(
    call: Callable[[], Any],
    env: Mapping[str, str] | None,
    extras: Sequence[str] = (),
) -> Any:
    try:
        return call()
    except SupplyError as exc:
        message = redact_secrets(exc.message, env, extras)
        if message != exc.message:
            raise type(exc)(exc.code, message, exc.exit_code) from None
        raise


def _request_json(
    client: HttpClient,
    provider: str,
    method: str,
    url: str,
    *,
    headers: Mapping[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = 30.0,
    retries: int = 0,
    env: Mapping[str, str] | None = None,
    extras: Sequence[str] = (),
    max_bytes: int = 8 * 1024 * 1024,
) -> Any:
    response = _redacted_call(
        lambda: client.request(
            method,
            url,
            headers=headers,
            data=data,
            timeout=timeout,
            max_bytes=max_bytes,
            retries=retries,
        ),
        env,
        extras,
    )
    if response.status != 200:
        raise _http_failure(provider, response, env, extras)
    try:
        return json.loads((response.body or b"").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("provider-error", f"{provider} 返回了无效的 JSON") from None


_COMMONS_LICENSE_URLS = {
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "pd": "https://creativecommons.org/publicdomain/mark/1.0/",
}


def _commons_license_url(raw_url: str, license_short: str) -> str:
    if raw_url:
        return raw_url.strip()
    text = _strip_html(license_short).lower()
    if not text:
        return ""
    if "cc0" in text:
        return _COMMONS_LICENSE_URLS["cc0"]
    if "public domain" in text or re.search(r"\bpd\b", text) or text.startswith("pdm"):
        return _COMMONS_LICENSE_URLS["pd"]
    normalized = re.sub(r"[\s_]+", "-", text)
    tokens = set(re.findall(r"by|nc|nd|sa", normalized))
    if "by" not in tokens:
        return ""
    code = "by"
    if "nc" in tokens:
        code += "-nc"
    if "nd" in tokens:
        code += "-nd"
    elif "sa" in tokens:
        code += "-sa"
    version_match = re.search(r"(\d+(?:\.\d+)?)", normalized)
    if not version_match:
        return ""
    version = version_match.group(1)
    if "." not in version:
        version = f"{version}.0"
    return f"https://creativecommons.org/licenses/{code}/{version}/"


def _commons_meta(extmetadata: Any, key: str) -> str:
    if not isinstance(extmetadata, dict):
        return ""
    item = extmetadata.get(key)
    if isinstance(item, dict):
        return _strip_html(item.get("value", ""))
    if isinstance(item, str):
        return _strip_html(item)
    return ""


def _commons_candidate(page: Any) -> Candidate | None:
    if not isinstance(page, dict) or "missing" in page:
        return None
    imageinfo = page.get("imageinfo")
    if not isinstance(imageinfo, list) or not imageinfo:
        return None
    info = imageinfo[0]
    if not isinstance(info, dict):
        return None
    ext = info.get("extmetadata") or {}
    raw_license_url = _commons_meta(ext, "LicenseUrl")
    license_short = (
        _commons_meta(ext, "LicenseShortName")
        or _commons_meta(ext, "License")
        or _commons_meta(ext, "UsageTerms")
    )
    if not license_short:
        return None
    license_url = _commons_license_url(raw_license_url, license_short)
    if not license_allowed(license_short, license_url):
        return None
    download_url = info.get("url")
    if not isinstance(download_url, str) or not download_url.strip():
        return None
    page_title = str(page.get("title") or "").strip()
    title = page_title.removeprefix("File:").strip() or "Untitled"
    creator = (
        _commons_meta(ext, "Artist")
        or _commons_meta(ext, "Credit")
        or str(info.get("user") or "").strip()
        or "Unknown"
    )
    landing_url = str(info.get("descriptionurl") or "").strip()
    if not landing_url:
        landing_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(
            page_title or f"File:{title}", safe=":"
        )
    attribution = (
        _commons_meta(ext, "Attribution")
        or f"{title} by {creator} ({license_short})"
    )
    page_id = page.get("pageid")
    candidate_id = str(page_id) if page_id is not None and str(page_id).strip() else page_title
    if not candidate_id:
        return None
    return Candidate(
        id=candidate_id,
        provider="commons",
        title=title,
        creator=creator,
        license=license_short,
        license_url=license_url,
        width=_int_or_none(info.get("width")),
        height=_int_or_none(info.get("height")),
        landing_url=landing_url,
        download_url=download_url.strip(),
        attribution=attribution,
    )


def _commons_pages(payload: Any) -> list[Any]:
    if not isinstance(payload, dict):
        return []
    query = payload.get("query")
    if not isinstance(query, dict):
        return []
    pages = query.get("pages")
    if isinstance(pages, dict):
        return list(pages.values())
    if isinstance(pages, list):
        return pages
    return []


def _commons_request_params_headers(user_agent: str) -> tuple[dict[str, str], dict[str, str]]:
    headers = {"User-Agent": user_agent, "Accept": "application/json"}
    return {"maxlag": "5", "format": "json"}, headers


def _search_commons(
    client: HttpClient,
    query: str,
    *,
    limit: int,
    orientation: str | None,
    min_width: int,
    license_type: str,
    user_agent: str,
    env: Mapping[str, str] | None,
) -> SearchResult:
    params, headers = _commons_request_params_headers(user_agent)
    params.update(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": "6",
            "gsrlimit": str(limit),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata|user",
        }
    )
    url = COMMONS_API_URL + "?" + urllib.parse.urlencode(params)
    payload = _request_json(
        client,
        "Wikimedia Commons",
        "GET",
        url,
        headers=headers,
        timeout=30.0,
        retries=1,
        env=env,
    )
    candidates: list[Candidate] = []
    for page in _commons_pages(payload):
        candidate = _commons_candidate(page)
        if candidate is None:
            continue
        if not _matches_filters(
            candidate, orientation=orientation, min_width=min_width, limit=limit
        ):
            continue
        candidates.append(candidate)
        if len(candidates) >= limit:
            break
    return SearchResult(candidates=candidates, warnings=[])


def _fetch_commons(
    client: HttpClient,
    provider_id: str,
    *,
    user_agent: str,
    env: Mapping[str, str] | None,
) -> Candidate:
    params, headers = _commons_request_params_headers(user_agent)
    params.update(
        {
            "action": "query",
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata|user",
        }
    )
    if provider_id.isdigit():
        params["pageids"] = provider_id
    else:
        params["titles"] = provider_id if provider_id.startswith("File:") else f"File:{provider_id}"
    url = COMMONS_API_URL + "?" + urllib.parse.urlencode(params)
    payload = _request_json(
        client,
        "Wikimedia Commons",
        "GET",
        url,
        headers=headers,
        timeout=30.0,
        retries=1,
        env=env,
    )
    pages = _commons_pages(payload)
    if not pages:
        raise ProviderError("provider-error", f"未找到 Commons 文件：{provider_id}")
    page = pages[0]
    if not isinstance(page, dict) or "missing" in page:
        raise ProviderError("provider-error", f"未找到 Commons 文件：{provider_id}")
    candidate = _commons_candidate(page)
    if candidate is None:
        raise ProviderError("provider-error", f"Commons 文件许可不受支持或缺少必要元数据：{provider_id}")
    return candidate


def _openverse_license_url(code: str, version: str, raw: Any) -> str:
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    code_l = code.lower()
    if code_l == "cc0":
        return _COMMONS_LICENSE_URLS["cc0"]
    if code_l in {"pdm", "pd"}:
        return _COMMONS_LICENSE_URLS["pd"]
    if code_l:
        ver = (version or "4.0").strip() or "4.0"
        return f"https://creativecommons.org/licenses/{code_l}/{ver}/"
    return ""


def _openverse_license_display(code: str, version: str) -> str:
    code_l = code.lower()
    if code_l == "cc0":
        return "CC0 1.0"
    if code_l in {"pdm", "pd"}:
        return "Public Domain Mark 1.0"
    upper = code_l.upper()
    return f"CC {upper}" + (f" {version}" if version else "")


def _openverse_candidate(item: Any) -> Candidate | None:
    if not isinstance(item, dict):
        return None
    item_id = item.get("id")
    if item_id is None or not str(item_id).strip():
        return None
    code = str(item.get("license") or "").strip().lower()
    version = str(item.get("license_version") or "").strip()
    if not code:
        return None
    if code in {"by-nc", "by-nc-sa", "by-nc-nd", "by-nd"} or not license_allowed(code, ""):
        return None
    license_url = _openverse_license_url(code, version, item.get("license_url"))
    if not license_allowed(code, license_url):
        return None
    download_url = item.get("url")
    if not isinstance(download_url, str) or not download_url.strip():
        return None
    title = str(item.get("title") or "").strip() or "Untitled"
    creator = str(item.get("creator") or "").strip() or "Unknown"
    landing_url = str(item.get("foreign_landing_url") or item.get("detail_url") or "").strip()
    attribution = (
        str(item.get("attribution") or "").strip()
        or f"{title} by {creator} ({_openverse_license_display(code, version)})"
    )
    return Candidate(
        id=str(item_id),
        provider="openverse",
        title=title,
        creator=creator,
        license=_openverse_license_display(code, version),
        license_url=license_url,
        width=_int_or_none(item.get("width")),
        height=_int_or_none(item.get("height")),
        landing_url=landing_url,
        download_url=download_url.strip(),
        attribution=attribution,
    )


def _openverse_headers(
    client: HttpClient,
    env: Mapping[str, str] | None,
    *,
    user_agent: str | None = None,
) -> tuple[dict[str, str], list[str], list[str]]:
    env_map = os.environ if env is None else env
    client_id = str(env_map.get("OPENVERSE_CLIENT_ID") or "").strip()
    client_secret = str(env_map.get("OPENVERSE_CLIENT_SECRET") or "").strip()
    if bool(client_id) != bool(client_secret):
        raise UsageError(
            "openverse-credentials",
            "Openverse 需要同时设置 OPENVERSE_CLIENT_ID 与 OPENVERSE_CLIENT_SECRET",
        )
    base_headers = {"Accept": "application/json"}
    if user_agent:
        base_headers["User-Agent"] = user_agent
    if not client_id:
        return (dict(base_headers), [OPENVERSE_ANONYMOUS_WARNING], [])
    body = urllib.parse.urlencode(
        {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret}
    ).encode("utf-8")
    headers = dict(base_headers)
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    payload = _request_json(
        client,
        "Openverse 认证",
        "POST",
        OPENVERSE_TOKEN_URL,
        headers=headers,
        data=body,
        timeout=30.0,
        retries=0,
        env=env,
        extras=[client_id, client_secret],
        max_bytes=1024 * 1024,
    )
    if not isinstance(payload, dict):
        raise ProviderError("provider-error", "Openverse 认证响应格式不正确")
    token = payload.get("access_token")
    if not isinstance(token, str) or not token.strip():
        raise ProviderError("provider-error", "Openverse 认证响应缺少 access_token")
    token = token.strip()
    authorized = dict(base_headers)
    authorized["Authorization"] = f"Bearer {token}"
    return (
        authorized,
        [],
        [client_id, client_secret, token],
    )


def _search_openverse(
    client: HttpClient,
    query: str,
    *,
    limit: int,
    orientation: str | None,
    min_width: int,
    license_type: str,
    env: Mapping[str, str] | None,
    user_agent: str | None = None,
) -> SearchResult:
    headers, warnings, extras = _openverse_headers(client, env, user_agent=user_agent)
    params = {
        "q": query,
        "page_size": str(limit),
        "license_type": "commercial" if license_type == "commercial" else "all",
    }
    url = OPENVERSE_IMAGES_URL + "?" + urllib.parse.urlencode(params)
    payload = _request_json(
        client,
        "Openverse",
        "GET",
        url,
        headers=headers,
        timeout=30.0,
        retries=1,
        env=env,
        extras=extras,
    )
    results: list[Candidate] = []
    items = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise ProviderError("provider-error", "Openverse 搜索响应格式不正确")
    for item in items:
        candidate = _openverse_candidate(item)
        if candidate is None:
            continue
        if not _matches_filters(
            candidate, orientation=orientation, min_width=min_width, limit=limit
        ):
            continue
        results.append(candidate)
        if len(results) >= limit:
            break
    return SearchResult(candidates=results, warnings=warnings)


def _fetch_openverse(
    client: HttpClient,
    provider_id: str,
    *,
    env: Mapping[str, str] | None,
    user_agent: str | None = None,
) -> Candidate:
    headers, _warnings, extras = _openverse_headers(client, env, user_agent=user_agent)
    url = OPENVERSE_IMAGES_URL + urllib.parse.quote(provider_id, safe="") + "/"
    payload = _request_json(
        client,
        "Openverse",
        "GET",
        url,
        headers=headers,
        timeout=30.0,
        retries=1,
        env=env,
        extras=extras,
    )
    candidate = _openverse_candidate(payload)
    if candidate is None:
        raise ProviderError("provider-error", f"Openverse 图片不存在或许可不受支持：{provider_id}")
    return candidate


def _resolve_user_agent(user_agent: str | None, env: Mapping[str, str] | None) -> str:
    env_map = os.environ if env is None else env
    override = str(env_map.get("DECK_IMAGE_USER_AGENT") or "").strip()
    if override:
        return override
    if user_agent and user_agent.strip():
        return user_agent.strip()
    return DEFAULT_IMAGE_USER_AGENT


def search_images(
    provider: str,
    query: str,
    *,
    limit: int = 10,
    orientation: str | None = None,
    min_width: int = 0,
    license_type: str = "commercial",
    user_agent: str | None = None,
    client: HttpClient | None = None,
    env: Mapping[str, str] | None = None,
) -> SearchResult:
    if provider not in ("commons", "openverse"):
        raise UsageError("invalid-provider", f"不支持的搜索 provider：{provider}")
    if not isinstance(limit, int) or isinstance(limit, bool) or not (1 <= limit <= 20):
        raise UsageError("invalid-limit", "limit 必须在 1 到 20 之间")
    if orientation not in (None, "landscape", "portrait", "square"):
        raise UsageError("invalid-orientation", "orientation 必须是 landscape、portrait 或 square")
    if isinstance(min_width, bool) or not isinstance(min_width, int) or min_width < 0:
        raise UsageError("invalid-min-width", "min-width 必须是非负整数")
    if license_type not in ("commercial", "all"):
        raise UsageError("invalid-license-type", "license-type 必须是 commercial 或 all")
    if not isinstance(query, str) or not query.strip():
        raise UsageError("missing-query", "搜索词不能为空")
    http = client or HttpClient()
    ua = _resolve_user_agent(user_agent, env)
    if provider == "commons":
        return _search_commons(
            http,
            query.strip(),
            limit=limit,
            orientation=orientation,
            min_width=min_width,
            license_type=license_type,
            user_agent=ua,
            env=env,
        )
    return _search_openverse(
        http,
        query.strip(),
        limit=limit,
        orientation=orientation,
        min_width=min_width,
        license_type=license_type,
        env=env,
        user_agent=ua,
    )


def fetch_image_metadata(
    provider: str,
    provider_id: str,
    *,
    user_agent: str | None = None,
    client: HttpClient | None = None,
    env: Mapping[str, str] | None = None,
) -> Candidate:
    if provider not in ("commons", "openverse"):
        raise UsageError("invalid-provider", f"不支持的 provider：{provider}")
    if not isinstance(provider_id, str) or not provider_id.strip():
        raise UsageError("missing-id", "provider 图片 ID 不能为空")
    if provider_id.startswith(("http://", "https://")):
        raise UsageError("invalid-id", "provider ID 不是 URL")
    http = client or HttpClient()
    ua = _resolve_user_agent(user_agent, env)
    if provider == "commons":
        return _fetch_commons(
            http,
            provider_id.strip(),
            user_agent=ua,
            env=env,
        )
    return _fetch_openverse(http, provider_id.strip(), env=env, user_agent=ua)


def download_image(
    url: str,
    *,
    user_agent: str | None = None,
    client: HttpClient | None = None,
    max_bytes: int = 20 * 1024 * 1024,
    timeout: float = 30.0,
    env: Mapping[str, str] | None = None,
    retries: int = 1,
) -> bytes:
    http = client or HttpClient()
    ua = _resolve_user_agent(user_agent, env)
    response = _redacted_call(
        lambda: http.request(
            "GET",
            url,
            headers={"User-Agent": ua, "Accept": "image/*,*/*;q=0.8"},
            timeout=timeout,
            max_bytes=max_bytes,
            retries=retries,
        ),
        env,
    )
    if response.status != 200:
        detail = _error_detail(response, env)
        message = f"图片下载失败（HTTP {response.status}）"
        if detail:
            message += f"：{detail}"
        raise ProviderError("download-failed", message)
    body = response.body or b""
    if not body:
        raise ProviderError("download-failed", "下载的图片内容为空")
    try:
        inspect_image(body)
    except ImageError as exc:
        raise SupplyError("invalid-image", str(exc), 1) from None
    return body


def _openai_size_for_ratio(aspect_ratio: str) -> str:
    match = re.fullmatch(r"\s*(\d+)\s*:\s*(\d+)\s*", aspect_ratio)
    if not match:
        raise UsageError("invalid-aspect-ratio", "aspect-ratio 必须是 W:H 形式的正整数比例")
    width = int(match.group(1))
    height = int(match.group(2))
    if width <= 0 or height <= 0:
        raise UsageError("invalid-aspect-ratio", "aspect-ratio 必须大于 0")
    ratio = width / float(height)
    if abs(ratio - 1.0) <= 0.02:
        return "1024x1024"
    if ratio > 1:
        if abs(ratio - 1.5) <= 0.05:
            return "1536x1024"
        clamped = min(3.0, ratio)
        short = int(round((1536 / clamped) / 16.0)) * 16
        short = max(512, min(1536, short))
        return f"1536x{short}"
    if abs((1.0 / ratio) - 1.5) <= 0.05:
        return "1024x1536"
    clamped = min(3.0, 1.0 / ratio)
    short = int(round((1536 / clamped) / 16.0)) * 16
    short = max(512, min(1536, short))
    return f"{short}x1536"


def _decode_base64_image(value: Any, provider_label: str) -> bytes:
    if not isinstance(value, str) or not value.strip():
        raise ProviderError("provider-error", f"{provider_label} 返回了空的图片数据")
    text = value.strip()
    if text.startswith("data:") and "," in text:
        text = text.split(",", 1)[1]
    try:
        data = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise ProviderError("provider-error", f"{provider_label} 返回的 base64 图片数据无效") from None
    if not data:
        raise ProviderError("provider-error", f"{provider_label} 返回了空的图片数据")
    return data


def _generate_inference(
    prompt: str,
    *,
    model: str,
    aspect_ratio: str | None,
    timeout_sec: float,
    env: Mapping[str, str] | None,
    workspace_root: str | Path | None,
    runner: Callable[..., Any] | None,
    which: Callable[[str], str | None] | None,
) -> bytes:
    env_map = os.environ if env is None else env
    api_key = str(env_map.get("INFERENCE_API_KEY") or "").strip()
    if not api_key:
        raise UsageError(
            "missing-credentials",
            "缺少 INFERENCE_API_KEY 环境变量，无法调用 inference.sh 生成图片",
        )
    which_fn = which or shutil.which
    cli_path = None
    cli_name = ""
    for name in ("belt", "infsh", "inferencesh"):
        found = which_fn(name)
        if found:
            cli_path = found
            cli_name = name
            break
    if not cli_path:
        raise RuntimeUnavailableError(
            "missing-cli",
            "找不到 inference.sh CLI（belt、infsh 或 inferencesh），请先安装并确保其在 PATH 中",
        )
    input_payload: dict[str, Any] = {"prompt": prompt}
    if aspect_ratio:
        input_payload["aspect_ratio"] = aspect_ratio
    run_env = dict(env_map)
    run_env["BELT_NON_INTERACTIVE"] = "1"
    run_env["INFERENCE_API_KEY"] = api_key
    run_fn = runner or subprocess.run
    with tempfile.TemporaryDirectory(prefix="deckkit-image-") as download_dir:
        command = [
            str(cli_path),
            "app",
            "run",
            model,
            "--input",
            json.dumps(input_payload, ensure_ascii=False),
            "--json",
            f"--download={download_dir}",
        ]
        cwd = str(workspace_root) if workspace_root is not None else None
        try:
            completed = run_fn(
                command,
                env=run_env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                cwd=cwd,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise SupplyError("timeout", f"图片生成超时（{timeout_sec:g} 秒）", 1) from None
        except OSError as exc:
            raise SupplyError(
                "cli-failed",
                redact_secrets(f"无法执行 inference.sh CLI（{cli_name}）：{exc}", env, [api_key]),
                1,
            ) from None
        if getattr(completed, "returncode", 1) != 0:
            stderr = str(getattr(completed, "stderr", "") or "")
            stdout = str(getattr(completed, "stdout", "") or "")
            detail = (stderr or stdout).strip().splitlines()
            excerpt = detail[-1][:200] if detail else ""
            message = f"inference.sh 生成失败（退出码 {completed.returncode}）"
            if excerpt:
                message += f"：{excerpt}"
            raise ProviderError("generation-failed", redact_secrets(message, env, [api_key]))
        files = sorted(path for path in Path(download_dir).rglob("*") if path.is_file())
        if not files:
            stdout = str(getattr(completed, "stdout", "") or "").strip()
            try:
                parsed = json.loads(stdout)
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if isinstance(parsed, dict):
                listed = parsed.get("files")
                if isinstance(listed, list):
                    for item in listed:
                        raw_path = item.get("path") if isinstance(item, dict) else item
                        if isinstance(raw_path, str):
                            candidate_path = Path(raw_path)
                            if candidate_path.is_file():
                                files.append(candidate_path)
            enumerated = sorted(Path(download_dir).rglob("*"))
            files.extend(path for path in enumerated if path.is_file() and path not in files)
        if not files:
            raise ProviderError("generation-failed", "inference.sh 未返回图片文件")
        for path in files:
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if not data:
                continue
            try:
                inspect_image(data)
            except ImageError:
                continue
            return data
        raise ProviderError("generation-failed", "inference.sh 返回的文件不是有效图片")


def _generation_timeout(deadline: float, clock: Callable[[], float], timeout_total: float) -> float:
    remaining = deadline - clock()
    if remaining <= 0:
        raise SupplyError("timeout", f"图片生成超时（{timeout_total:g} 秒）", 1)
    return remaining


def _generate_openai(
    prompt: str,
    *,
    model: str,
    aspect_ratio: str | None,
    deadline: float,
    clock: Callable[[], float],
    timeout_total: float,
    env: Mapping[str, str] | None,
    client: HttpClient,
    max_bytes: int,
) -> bytes:
    env_map = os.environ if env is None else env
    api_key = str(env_map.get("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise UsageError("missing-credentials", "缺少 OPENAI_API_KEY 环境变量，无法调用 OpenAI 生成图片")
    payload: dict[str, Any] = {"model": model, "prompt": prompt, "n": 1}
    if aspect_ratio:
        payload["size"] = _openai_size_for_ratio(aspect_ratio)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    response = _redacted_call(
        lambda: client.request(
            "POST",
            OPENAI_IMAGES_URL,
            headers=headers,
            data=data,
            timeout=_generation_timeout(deadline, clock, timeout_total),
            max_bytes=max(64 * 1024 * 1024, max_bytes * 2),
            retries=0,
        ),
        env,
        [api_key],
    )
    if response.status != 200:
        raise _http_failure("OpenAI", response, env, [api_key])
    try:
        parsed = json.loads((response.body or b"").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("provider-error", "OpenAI 返回了无效的 JSON") from None
    items = parsed.get("data") if isinstance(parsed, dict) else None
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise ProviderError("provider-error", "OpenAI 响应缺少图片数据")
    first = items[0]
    if isinstance(first.get("b64_json"), str):
        return _decode_base64_image(first["b64_json"], "OpenAI")
    url = first.get("url")
    if isinstance(url, str) and url.strip():
        return download_image(
            url,
            user_agent=DEFAULT_IMAGE_USER_AGENT,
            client=client,
            max_bytes=max_bytes,
            timeout=_generation_timeout(deadline, clock, timeout_total),
            env=env,
            retries=0,
        )
    raise ProviderError("provider-error", "OpenAI 响应缺少 b64_json 或 url")


def _generate_gemini(
    prompt: str,
    *,
    model: str,
    aspect_ratio: str | None,
    deadline: float,
    clock: Callable[[], float],
    timeout_total: float,
    env: Mapping[str, str] | None,
    client: HttpClient,
    max_bytes: int,
) -> bytes:
    env_map = os.environ if env is None else env
    api_key = str(env_map.get("GOOGLE_API_KEY") or env_map.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise UsageError(
            "missing-credentials",
            "缺少 GEMINI_API_KEY 或 GOOGLE_API_KEY 环境变量，无法调用 Gemini 生成图片",
        )
    safe_model = urllib.parse.quote(model, safe="-._")
    url = f"{GEMINI_API_BASE}/{safe_model}:generateContent"
    generation_config: dict[str, Any] = {"responseModalities": ["IMAGE"]}
    if aspect_ratio:
        generation_config["imageConfig"] = {"aspectRatio": aspect_ratio}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": generation_config,
    }
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    response = _redacted_call(
        lambda: client.request(
            "POST",
            url,
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=_generation_timeout(deadline, clock, timeout_total),
            max_bytes=max(64 * 1024 * 1024, max_bytes * 2),
            retries=0,
        ),
        env,
        [api_key],
    )
    if response.status != 200:
        raise _http_failure("Gemini", response, env, [api_key])
    try:
        parsed = json.loads((response.body or b"").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("provider-error", "Gemini 返回了无效的 JSON") from None
    candidates = parsed.get("candidates") if isinstance(parsed, dict) else None
    if not isinstance(candidates, list) or not candidates:
        raise ProviderError("provider-error", "Gemini 未返回图片（可能被安全策略拒绝）")
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        content = candidate.get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list):
            continue
        for part in parts:
            if not isinstance(part, dict):
                continue
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict):
                raw_data = inline.get("data")
                if isinstance(raw_data, str) and raw_data.strip():
                    return _decode_base64_image(raw_data, "Gemini")
    raise ProviderError("provider-error", "Gemini 响应缺少 inlineData 图片数据")


def generate_image(
    provider: str,
    prompt: str,
    *,
    model: str | None = None,
    aspect_ratio: str | None = None,
    timeout_sec: float = 300.0,
    env: Mapping[str, str] | None = None,
    client: HttpClient | None = None,
    workspace_root: str | Path | None = None,
    runner: Callable[..., Any] | None = None,
    which: Callable[[str], str | None] | None = None,
    max_bytes: int = 20 * 1024 * 1024,
    clock: Callable[[], float] = time.monotonic,
) -> GenerationResult:
    if provider not in DEFAULT_GENERATION_MODELS:
        raise UsageError("invalid-provider", f"不支持的生成 provider：{provider}")
    if not isinstance(prompt, str) or not prompt.strip():
        raise UsageError("missing-prompt", "prompt 不能为空")
    if len(prompt) > 2000:
        raise UsageError("prompt-too-long", "prompt 最长 2000 字符")
    if isinstance(timeout_sec, bool) or not isinstance(timeout_sec, (int, float)) or timeout_sec <= 0:
        raise UsageError("invalid-timeout", "timeout 必须是正数")
    if aspect_ratio is not None:
        match = re.fullmatch(r"\s*(\d+)\s*:\s*(\d+)\s*", aspect_ratio)
        if not match or int(match.group(1)) <= 0 or int(match.group(2)) <= 0:
            raise UsageError("invalid-aspect-ratio", "aspect-ratio 必须是 W:H 形式的正整数比例")
        aspect_ratio = f"{int(match.group(1))}:{int(match.group(2))}"
    selected_model = (model or "").strip() or DEFAULT_GENERATION_MODELS[provider]
    if provider == "inference":
        data = _generate_inference(
            prompt.strip(),
            model=selected_model,
            aspect_ratio=aspect_ratio,
            timeout_sec=float(timeout_sec),
            env=env,
            workspace_root=workspace_root,
            runner=runner,
            which=which,
        )
    else:
        timeout_total = float(timeout_sec)
        deadline = clock() + timeout_total
        http = client or HttpClient()
        if provider == "openai":
            data = _generate_openai(
                prompt.strip(),
                model=selected_model,
                aspect_ratio=aspect_ratio,
                deadline=deadline,
                clock=clock,
                timeout_total=timeout_total,
                env=env,
                client=http,
                max_bytes=max_bytes,
            )
        else:
            data = _generate_gemini(
                prompt.strip(),
                model=selected_model,
                aspect_ratio=aspect_ratio,
                deadline=deadline,
                clock=clock,
                timeout_total=timeout_total,
                env=env,
                client=http,
                max_bytes=max_bytes,
            )
    try:
        inspect_image(data)
    except ImageError as exc:
        raise ProviderError("invalid-image", f"{provider} 未返回有效图片：{exc}") from None
    license_name, license_url = GENERATION_LICENSE_INFO[provider]
    return GenerationResult(
        provider=provider,
        model=selected_model,
        data=data,
        license=license_name,
        license_url=license_url,
    )
