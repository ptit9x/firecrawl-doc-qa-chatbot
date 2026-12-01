"""Chunking + BM25 index, persisted to disk as JSON + pickle."""

from __future__ import annotations

import json
import pickle
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

TOKEN_RE = re.compile(r"[a-z0-9à-ỹ]+", re.IGNORECASE)


CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def tokenize(text: str) -> list[str]:
    text = CAMEL_RE.sub(" ", text)  # fromEpochMilliseconds -> from Epoch Milliseconds
    return TOKEN_RE.findall(text.lower())


def chunk_markdown(markdown: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    """Split on headings first, then window long sections."""
    sections = re.split(r"\n(?=#{1,4} )", markdown)
    chunks: list[str] = []
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        if len(sec) <= max_chars:
            chunks.append(sec)
            continue
        start = 0
        while start < len(sec):
            chunks.append(sec[start : start + max_chars])
            start += max_chars - overlap
    return [c for c in chunks if len(c.strip()) > 40]


class Index:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks  # each: {text, url, title}
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])

    def search(self, query: str, k: int = 5) -> list[dict]:
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        out = []
        for i in ranked:
            if scores[i] <= 0:
                continue
            out.append({**self.chunks[i], "score": float(scores[i])})
        return out

    def save(self, path: Path) -> None:
        with open(path, "wb") as f:
            pickle.dump({"chunks": self.chunks}, f)

    @classmethod
    def load(cls, path: Path) -> "Index":
        with open(path, "rb") as f:
            data = pickle.load(f)
        return cls(data["chunks"])


def build_index(documents: list[dict]) -> Index:
    chunks: list[dict] = []
    for doc in documents:
        for piece in chunk_markdown(doc["markdown"]):
            chunks.append({"text": piece, "url": doc["url"], "title": doc["title"]})
    return Index(chunks)


def save_corpus(documents: list[dict], path: Path) -> None:
    path.write_text(json.dumps(documents, ensure_ascii=False, indent=1), encoding="utf-8")
