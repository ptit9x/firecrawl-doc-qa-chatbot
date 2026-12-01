"""Scrape a single page through the Firecrawl SDK backend and show a preview.

Usage:
    python scrape_one.py <url>
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from crawler import get_backend  # noqa: E402


def main() -> None:
    url = sys.argv[1]
    backend = get_backend()
    print(f"Backend: {backend.name}")
    print(f"Scraping {url} ...")
    doc = backend.scrape(url)
    md = doc["markdown"]
    print(f"Title: {doc['title']}")
    print(f"Markdown: {len(md)} chars")
    print("--- first lines ---")
    for line in md.splitlines()[:12]:
        if line.strip():
            print(line[:150])


if __name__ == "__main__":
    main()
