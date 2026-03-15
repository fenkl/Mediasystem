import re
import logging
from urllib.parse import urlparse, urljoin, quote, urlencode
from flask import current_app
from backend.core.config import Config

config: Config = Config()
log: logging.Logger = config.get_logger()


def is_allowed(target: str) -> bool:
    """Prüft, ob die Ziel-URL laut Config auf der Whitelist steht."""
    u = urlparse(target)
    allowed_urls = current_app.config.get("ALLOWED_URLS", [])
    allowed = (
            u.scheme in ("http", "https")
            and u.hostname in allowed_urls
    )
    if not allowed:
        log.warning(f"Zugriff auf URL '{target}' verweigert (Hostname: {u.hostname}, Whitelist: {allowed_urls})")
    else:
        log.info(f"Zugriff auf URL '{target}' erlaubt.")
    return allowed


def strip_sourcemap_comments(js_text: str) -> str:
    """Entfernt Sourcemap-Kommentare, um 404-Fehler in den Logs zu vermeiden."""
    js_text = re.sub(r'^\s*//#\s*sourceMappingURL=.*$', '', js_text, flags=re.M)
    js_text = re.sub(r'/\*#\s*sourceMappingURL=.*?\*/', '', js_text, flags=re.S)
    return js_text


def proxify(abs_url: str, mode: str = "asset", duration: int = 0) -> str:
    """Baut die Ziel-URL in eine lokale Proxy-URL um."""
    if not abs_url:
        return abs_url
    if abs_url.startswith("/api/mediapc/urlproxy"):
        return abs_url

    log.info(f"Proxify URL: {abs_url} (Mode: {mode})")
    q = {"mode": mode, "url": abs_url}
    if mode == "page" and duration:
        q["d"] = int(duration)
    return "/api/mediapc/urlproxy?" + urlencode(q, quote_via=quote, safe="")


def rewrite_css(css: str, base_url: str) -> str:
    """Schreibt url() und @import Befehle im CSS auf den Proxy um."""

    def _css_url(m):
        inner = (m.group(1) or "").strip().strip('\'"')
        if not inner or inner.startswith(("data:", "javascript:")):
            return m.group(0)
        abs_url = urljoin(base_url, inner)
        return f'url("{proxify(abs_url, mode="asset")}")'

    css = re.sub(r'url\(\s*([^)]+?)\s*\)', _css_url, css, flags=re.I)

    def _imp(m):
        val = (m.group(1) or "").strip().strip('\'"')
        if not val or val.startswith(("data:", "javascript:")):
            return m.group(0)
        abs_url = urljoin(base_url, val)
        return f'@import url("{proxify(abs_url, mode="asset")}")'

    css = re.sub(r'@import\s+(?:url\()?["\']([^"\')]+)["\']\)?', _imp, css, flags=re.I)
    return css


def rewrite_srcset(srcset: str, base_url: str) -> str:
    """Schreibt srcset-Attribute für Bilder auf den Proxy um."""
    parts = []
    for item in srcset.split(","):
        item = item.strip()
        if not item:
            continue
        seg = item.split()
        url = seg[0]
        rest = " ".join(seg[1:])
        abs_url = urljoin(base_url, url)
        parts.append((proxify(abs_url) + ((" " + rest) if rest else "")).strip())
    return ", ".join(parts)


def rewrite_html(html: str, base_url: str) -> str:
    """Injiziert den Base-Tag und schreibt alle href/src/srcset-Tags auf den Proxy um."""
    base_dir = base_url if base_url.endswith("/") else base_url.rsplit("/", 1)[0] + "/"

    if re.search(r"<base\b", html, flags=re.I):
        html = re.sub(r"<base\b[^>]*>", f'<base href="{base_dir}">', html, flags=re.I)
    else:
        if re.search(r"<head\b", html, flags=re.I):
            html = re.sub(r"(<head[^>]*>)", r"\1" + f'<base href="{base_dir}">', html, flags=re.I, count=1)
        else:
            html = f'<base href="{base_dir}">' + html

    def repl_attr(attr: str, html_in: str) -> str:
        pattern = rf'(\b{attr}\s*=\s*)(["\'])(.*?)\2'

        def _r(m):
            pre, q, val = m.group(1), m.group(2), (m.group(3) or "").strip()
            if not val or val.startswith(("data:", "javascript:", "mailto:", "#")):
                return m.group(0)
            abs_url = urljoin(base_url, val)
            return f"{pre}{q}{proxify(abs_url, mode='asset')}{q}"

        return re.sub(pattern, _r, html_in, flags=re.I)

    for a in ("src", "href", "poster", "data", "action"):
        html = repl_attr(a, html)

    def _srcset(m):
        pre, q, val = m.group(1), m.group(2), m.group(3) or ""
        return f'{pre}{q}{rewrite_srcset(val, base_url)}{q}'

    html = re.sub(r'(\bsrcset\s*=\s*)(["\'])(.*?)\2', _srcset, html, flags=re.I)

    def _css_url(m):
        inner = (m.group(1) or "").strip().strip('\'"')
        if not inner or inner.startswith(("data:", "javascript:")):
            return m.group(0)
        abs_url = urljoin(base_url, inner)
        return f'url("{proxify(abs_url, mode="asset")}")'

    html = re.sub(r'url\(\s*([^)]+?)\s*\)', _css_url, html, flags=re.I)

    return html

