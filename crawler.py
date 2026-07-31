from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup

from config import (
    CRAWL_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    SKIP_EXTENSIONS,
    USER_AGENT,
)


@dataclass
class CrawledPage:
    url: str
    title: str
    text: str


def _normalize_url(url: str) -> str:
    url, _ = urldefrag(url)
    if url.endswith("/") and url.count("/") > 2:
        url = url.rstrip("/")
    return url


def _is_same_domain(url: str, root_netloc: str) -> bool:
    return urlparse(url).netloc == root_netloc


def _should_skip(url: str) -> bool:
    lowered = url.lower()
    return any(lowered.split("?")[0].endswith(ext) for ext in SKIP_EXTENSIONS)


def _extract_text_and_links(html: str, page_url: str) -> tuple[str, str, list[str]]:
    """Returns (title, clean_text, list_of_absolute_links)."""
    soup = BeautifulSoup(html, "lxml")

    for tag in soup(["script", "style", "noscript", "nav", "footer", "header",
                      "svg", "form", "iframe"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else page_url

    raw_text = soup.get_text(separator=" ")
    clean_text = " ".join(raw_text.split())

    links = []
    for a in soup.find_all("a", href=True):
        absolute = urljoin(page_url, a["href"])
        links.append(absolute)

    return title, clean_text, links


class WebsiteCrawler:

    def __init__(
        self,
        base_url: str,
        max_pages: int = 40,
        delay: float = CRAWL_DELAY_SECONDS,
        timeout: int = REQUEST_TIMEOUT_SECONDS,
    ):
        self.base_url = _normalize_url(base_url)
        self.root_netloc = urlparse(self.base_url).netloc
        self.max_pages = max_pages
        self.delay = delay
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def crawl(
        self,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> list[CrawledPage]:
        visited: set[str] = set()
        queue: deque[str] = deque([self.base_url])
        results: list[CrawledPage] = []

        while queue and len(results) < self.max_pages:
            url = _normalize_url(queue.popleft())
            if url in visited or _should_skip(url):
                continue
            visited.add(url)

            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type:
                    continue

                title, text, links = _extract_text_and_links(response.text, url)

                if text.strip():
                    results.append(CrawledPage(url=url, title=title, text=text))

                for link in links:
                    link = _normalize_url(link)
                    if (
                        link not in visited
                        and _is_same_domain(link, self.root_netloc)
                        and not _should_skip(link)
                        and link.startswith("http")
                    ):
                        queue.append(link)

            except requests.RequestException:
                pass
            finally:
                if progress_callback:
                    progress_callback(len(results), self.max_pages, url)
                time.sleep(self.delay)

        return results
