"""Question answering over the index.

Default mode is EXTRACTIVE and needs no API key: the best-matching
sentences are picked from the top retrieved chunks (scored by query-term
overlap + BM25 chunk score), lightly stitched, and always returned with
their source URLs.

If ``LLM_API_KEY`` is set (OpenAI-compatible endpoint; ``LLM_BASE_URL``
and ``LLM_MODEL`` optional), the retrieved chunks are instead handed to
that model to compose an answer, still with citations appended.
"""

from __future__ import annotations

import os
import re

from index import Index, tokenize

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
BARE_PATH_RE = re.compile(r"\s/[a-z]{2}-[A-Z]{2}/docs/\S+")


def _clean(text: str) -> str:
    text = LINK_RE.sub(r"\1", text)  # [label](url) -> label
    text = BARE_PATH_RE.sub("", text)  # leftover bare MDN paths
    text = re.sub(r"[*_`#>\[\]()]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extractive_answer(question: str, hits: list[dict], max_sentences: int = 6) -> str:
    q_terms = set(tokenize(question))
    scored: list[tuple[float, str, str]] = []
    for hit in hits:
        for sent in SENT_SPLIT.split(hit["text"]):
            s = _clean(sent)
            if len(s) < 40 or len(s) > 500:
                continue
            if s.lower().count("optional") >= 2:
                continue  # MDN parameter-table boilerplate, not prose
            overlap = len(q_terms & set(tokenize(s)))
            if overlap == 0:
                continue
            scored.append((overlap * 2 + hit["score"] / 10.0, s, hit["url"]))
    scored.sort(key=lambda t: -t[0])
    picked, seen_urls, seen_keys = [], [], set()
    for _, s, url in scored:
        key = re.sub(r"[^a-z0-9]", "", s.lower())[:80]  # near-duplicate guard
        if key not in seen_keys:
            picked.append(s)
            seen_keys.add(key)
        if url not in seen_urls:
            seen_urls.append(url)
        if len(picked) >= max_sentences:
            break
    if not picked:
        return "I could not find a passage in the crawled pages that answers this."
    return " ".join(picked)


def llm_answer(question: str, hits: list[dict]) -> str:
    import httpx

    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    context = "\n\n".join(f"Source: {h['url']}\n{h['text']}" for h in hits)
    resp = httpx.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"},
        json={
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "Answer using ONLY the provided sources. Cite source URLs inline.",
                },
                {"role": "user", "content": f"Sources:\n{context}\n\nQuestion: {question}"},
            ],
        },
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def answer_question(index: Index, question: str, k: int = 5) -> dict:
    hits = index.search(question, k=k)
    if not hits:
        return {"question": question, "answer": "No matching pages in the corpus.", "sources": []}
    if os.environ.get("LLM_API_KEY"):
        mode, text = "llm", llm_answer(question, hits)
    else:
        mode, text = "extractive", extractive_answer(question, hits)
    sources = list(dict.fromkeys(h["url"] for h in hits))
    return {"question": question, "answer": text, "sources": sources, "mode": mode}
