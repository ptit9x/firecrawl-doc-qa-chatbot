"""Crawl a site section and build the persisted index.

Usage:
    python crawl_site.py <start_url> [--limit 20] [--depth 2]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from crawler import get_backend  # noqa: E402
from index import build_index, save_corpus  # noqa: E402

DATA = Path(__file__).parent.parent / "data"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--depth", type=int, default=2)
    args = ap.parse_args()

    backend = get_backend()
    print(f"Backend: {backend.name}")
    print(f"Crawling {args.url} (limit={args.limit}, depth={args.depth}) ...")
    docs = backend.crawl(args.url, limit=args.limit, max_depth=args.depth)
    print(f"Crawled {len(docs)} pages")
    if not docs:
        raise SystemExit("No documents crawled — aborting.")

    DATA.mkdir(exist_ok=True)
    save_corpus(docs, DATA / "corpus.json")
    idx = build_index(docs)
    idx.save(DATA / "index.pkl")
    print(f"Indexed {len(idx.chunks)} chunks from {len(docs)} pages")
    print(f"Saved: {DATA / 'corpus.json'}, {DATA / 'index.pkl'}")


if __name__ == "__main__":
    main()
