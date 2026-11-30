"""Validation and HTML sanitization without network access."""

from __future__ import annotations

import html
import ipaddress
import re
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


class ValidationError(ValueError):
    """An input cannot safely enter the archive."""


SECRET_KEYS = {
    "cookie", "cookies", "authorization", "password", "access_token",
    "refresh_token", "session_token", "sessdata", "csrf", "api_key",
}
TRACKING_KEYS = {
    "spm_id_from", "vd_source", "from_source", "share_source", "share_medium",
    "share_plat", "share_session_id", "share_tag", "unique_k", "timestamp",
}
PLATFORM_HOSTS = {
    "bilibili": {"www.bilibili.com", "t.bilibili.com", "space.bilibili.com", "live.bilibili.com"},
    "zhihu": {"www.zhihu.com", "zhuanlan.zhihu.com"},
}


def reject_secrets(value, path="input"):
    if isinstance(value, dict):
        for key, entry in value.items():
            if str(key).lower() in SECRET_KEYS:
                raise ValidationError(f"Credentials are prohibited at {path}.{key}")
            reject_secrets(entry, f"{path}.{key}")
    elif isinstance(value, list):
        for index, entry in enumerate(value):
            reject_secrets(entry, f"{path}[{index}]")


def safe_url(value, *, platform=None):
    if not isinstance(value, str) or not value:
        raise ValidationError("A nonempty HTTPS URL is required")
    if re.search(r"[\x00-\x20\x7f\\]", value):
        raise ValidationError("Whitespace, controls, and backslashes are prohibited in URLs")
    parts = urlsplit(html.unescape(value))
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not host or parts.username or parts.password:
        raise ValidationError("Only public HTTPS URLs without credentials are allowed")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValidationError("Invalid URL port") from exc
    if port not in (None, 443):
        raise ValidationError("Only the standard HTTPS port is allowed")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal")):
        raise ValidationError("Local URLs are prohibited")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        if "." not in host:
            raise ValidationError("A public hostname is required")
    else:
        if not address.is_global:
            raise ValidationError("Private network URLs are prohibited")
    if platform and host not in PLATFORM_HOSTS[platform]:
        raise ValidationError(f"Source URL must belong to {platform}")
    params = parse_qsl(parts.query, keep_blank_values=True)
    if any(key.lower() in SECRET_KEYS for key, _ in params):
        raise ValidationError("Credential query parameters are prohibited")
    params = [(key, val) for key, val in params if key.lower() not in TRACKING_KEYS and not key.lower().startswith("utm_")]
    path = parts.path or "/"
    if host.endswith("bilibili.com"):
        path = re.sub(r"^/(?:zh-Hans|zh-Hant|en|en-US)(?=/|$)", "", path) or "/"
    return urlunsplit(("https", host, path, urlencode(params), parts.fragment))


ALLOWED_TAGS = {
    "p", "div", "span", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i", "u", "s", "code", "pre", "blockquote", "ul",
    "ol", "li", "a", "img", "table", "thead", "tbody", "tfoot", "tr", "th",
    "td", "caption", "sup", "sub", "figure", "figcaption",
}
FORBIDDEN_TAGS = {"script", "style", "iframe", "object", "embed", "form", "base", "link", "meta", "svg", "math", "template"}
VOID_TAGS = {"br", "hr", "img"}
BLOCK_TAGS = {"p", "div", "br", "hr", "li", "blockquote", "pre", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}


class SafeHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.plain = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag in FORBIDDEN_TAGS:
            raise ValidationError(f"Active or unsupported HTML element: {tag}")
        if tag not in ALLOWED_TAGS:
            raise ValidationError(f"HTML element is not allowlisted: {tag}")
        clean = []
        for name, value in attrs:
            if name.startswith("on") or name in {"style", "srcdoc", "srcset", "id"}:
                raise ValidationError(f"Unsafe HTML attribute: {name}")
            if name in {"href", "src"}:
                if (tag, name) not in {("a", "href"), ("img", "src")}:
                    raise ValidationError("Unexpected URL-bearing attribute")
                clean.append((name, safe_url(value)))
            elif name in {"alt", "title", "data-tex"}:
                clean.append((name, value or ""))
            elif name in {"colspan", "rowspan"} and tag in {"td", "th"}:
                if not (value or "").isdigit() or not 1 <= int(value) <= 100:
                    raise ValidationError("Invalid table span")
                clean.append((name, value))
            elif name in {"target", "rel", "loading", "referrerpolicy"}:
                continue
            else:
                raise ValidationError(f"HTML attribute is not allowlisted: {name}")
        if tag == "a":
            clean.extend([("target", "_blank"), ("rel", "noopener noreferrer")])
        if tag == "img":
            if not any(key == "src" for key, _ in clean):
                raise ValidationError("An image requires a safe src")
            clean.extend([("loading", "lazy"), ("referrerpolicy", "no-referrer")])
        rendered = "".join(f' {key}="{html.escape(value, quote=True)}"' for key, value in clean)
        self.parts.append(f"<{tag}{rendered}>")
        if tag in BLOCK_TAGS:
            self.plain.append("\n")
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack or self.stack[-1] != tag:
            raise ValidationError("Unbalanced HTML is prohibited")
        self.stack.pop()
        self.parts.append(f"</{tag}>")
        if tag in BLOCK_TAGS:
            self.plain.append("\n")

    def handle_data(self, value):
        self.parts.append(html.escape(value))
        self.plain.append(value)

    def handle_decl(self, decl):
        raise ValidationError("HTML declarations are prohibited")

    def unknown_decl(self, data):
        raise ValidationError("HTML declarations are prohibited")


def sanitize_html(value):
    if not isinstance(value, str):
        raise ValidationError("Body HTML must be a string")
    parser = SafeHTML()
    try:
        parser.feed(value)
        parser.close()
    except (ValueError, AssertionError) as exc:
        raise ValidationError(str(exc)) from exc
    if parser.stack:
        raise ValidationError("Unclosed HTML elements are prohibited")
    return "".join(parser.parts), re.sub(r"\n{3,}", "\n\n", "".join(parser.plain)).strip()

