"""Crawler backends behind one Firecrawl-shaped interface.

Two backends, same output shape: a list of documents
``{"url": str, "title": str, "markdown": str}`` — mirroring what the
Firecrawl API returns for scrape/crawl (``markdown`` + ``metadata.sourceURL``
/ ``metadata.title``).

Backend selection (in ``get_backend``):
- If ``FIRECRAWL_API_URL`` is set in the environment, use the official
  ``firecrawl-py`` SDK pointed at that URL (a real self-hosted Firecrawl,
  or the cloud API with ``FIRECRAWL_API_KEY``).
- Otherwise use :class:`LocalShimBackend`, a local crawler that fetches
  pages over HTTP, extracts the main content with readability and converts
  it to Markdown. It implements the same scrape/crawl contract so the rest
  of the pipeline (chunking, indexing, Q&A) is identical either way.

On this VM Docker is unavailable and Redis/RabbitMQ are not installed, so
the self-hosted Firecrawl stack cannot run; the demo therefore runs on the
local shim by default. See README.md.
"""

from __future__ import annotations

import os
import re
import time
from collections import deque
from urllib.parse import urljoin, urlparse

import httpx

USER_AGENT = "firecrawl-chatbot-demo/0.1 (local demo crawler)"


# ---------------------------------------------------------------------------
# Backend 1: real Firecrawl via the official SDK
# ---------------------------------------------------------------------------
class SdkBackend:
    name = "firecrawl-sdk"

    def __init__(self, api_url: str, api_key: str | None = None):
        # firecrawl-py >=4.x: unified client is `Firecrawl` (v2 methods
        # .scrape/.crawl); older code used FirecrawlApp.scrape_url (v1).
        try:
            from firecrawl import Firecrawl

            self.app = Firecrawl(api_key=api_key or "local", api_url=api_url)
            self._v2 = True
        except Exception:
            from firecrawl import FirecrawlApp

            self.app = FirecrawlApp(api_key=api_key or "local", api_url=api_url)
            self._v2 = False

    @staticmethod
    def _doc(item, fallback_url: str) -> dict | None:
        md = getattr(item, "markdown", None) or (item.get("markdown") if isinstance(item, dict) else "")
        if not md:
            return None
        meta = getattr(item, "metadata", None) or (item.get("metadata") if isinstance(item, dict) else {}) or {}
        if isinstance(meta, dict):
            src = meta.get("source_url") or meta.get("sourceURL") or meta.get("url") or fallback_url
            title = meta.get("title", "") or src
        else:
            src = getattr(meta, "source_url", None) or getattr(meta, "sourceURL", None) or fallback_url
            title = getattr(meta, "title", "") or src
        return {"url": src, "title": title, "markdown": md}

    def scrape(self, url: str) -> dict:
        if self._v2:
            res = self.app.scrape(url, formats=["markdown"], only_main_content=True)
            doc = self._doc(res, url)
            return doc or {"url": url, "title": url, "markdown": ""}
        res = self.app.scrape_url(url, formats=["markdown"])
        doc = self._doc(res, url)
        return doc or {"url": url, "title": url, "markdown": ""}

    def crawl(self, start_url: str, limit: int = 20, max_depth: int = 2) -> list[dict]:
        if self._v2:
            res = self.app.crawl(
                start_url,
                limit=limit,
                max_discovery_depth=max_depth,
                formats=["markdown"],
                only_main_content=True,
            )
            items = getattr(res, "data", None) or (res.get("data") if isinstance(res, dict) else []) or []
        else:
            res = self.app.crawl_url(start_url, limit=limit, max_depth=max_depth)
            items = getattr(res, "data", None) or (res.get("data") if isinstance(res, dict) else []) or []
        docs = []
        for item in items:
            doc = self._doc(item, start_url)
            if doc:
                docs.append(doc)
        return docs


# ---------------------------------------------------------------------------
# Backend 2: local shim (HTTP fetch + readability + markdownify)
# ---------------------------------------------------------------------------
class LocalShimBackend:
    name = "local-shim (httpx + readability + markdownify)"

    def __init__(self):
        # NOTE: trust_env=False + explicit proxy — httpx's env parsing
        # crashes on this VM's no_proxy list (bracketed IPv6 entries).
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None
        # The egress proxy MITMs TLS; its CA is in SSL_CERT_FILE.
        verify = os.environ.get("SSL_CERT_FILE") or True
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
            timeout=30.0,
            proxy=proxy,
            verify=verify,
            trust_env=False,
        )

    def scrape(self, url: str) -> dict:
        from markdownify import markdownify as md_convert
        from readability import Document

        resp = self.client.get(url)
        resp.raise_for_status()
        html = resp.text
        doc = Document(html)
        title = doc.short_title() or url
        content_html = doc.summary(html_partial=True)
        markdown = md_convert(content_html, heading_style="ATX")
        markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()
        return {"url": str(resp.url), "title": title, "markdown": markdown}

    def crawl(self, start_url: str, limit: int = 20, max_depth: int = 2) -> list[dict]:
        """Breadth-first crawl restricted to the start URL's path prefix."""
        from bs4 import BeautifulSoup

        start = urlparse(start_url)
        prefix = start.path.rsplit("/", 1)[0] + "/"
        seen: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(start_url, 0)])
        docs: list[dict] = []

        while queue and len(docs) < limit:
            url, depth = queue.popleft()
            url = url.split("#")[0]
            if not url or url in seen:
                continue
            seen.add(url)
            try:
                page = self.scrape(url)
            except Exception as exc:  # keep crawling past bad pages
                print(f"  [skip] {url}: {exc}")
                continue
            if len(page["markdown"]) < 200:  # nav/ stub page, not content
                continue
            docs.append(page)
            print(f"  [ok] {url} ({len(page['markdown'])} chars)")
            if depth >= max_depth:
                continue
            try:
                resp = self.client.get(url)
                soup = BeautifulSoup(resp.text, "html.parser")
            except Exception:
                continue
            for a in soup.find_all("a", href=True):
                nxt = urljoin(url, a["href"]).split("#")[0]
                p = urlparse(nxt)
                if (
                    p.netloc == start.netloc
                    and p.path.startswith(prefix)
                    and not re.search(r"\.(png|jpg|svg|css|js|ico|pdf)$", p.path)
                ):
                    queue.append((nxt, depth + 1))
            time.sleep(0.3)  # be polite
        return docs


def get_backend():
    api_url = os.environ.get("FIRECRAWL_API_URL", "").strip()
    if api_url:
        return SdkBackend(api_url, os.environ.get("FIRECRAWL_API_KEY") or None)
    return LocalShimBackend()
