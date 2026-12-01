# Firecrawl Doc Q&A Chatbot

Turn any documentation website into a question-answering chatbot — with sources.

This repo is the hands-on demo from the YouTube video
**“Dựng Chatbot Hỏi Đáp Tài Liệu Bằng Firecrawl — Làm Thật Từ A–Z”**
on the channel [Lập trình là cuộc sống](https://www.youtube.com/@laptrinhlacuocsong)
(🇻🇳 Vietnamese — English summary below). Everything in the video is run
for real in this repo: a live Firecrawl Cloud crawl, a real index, and
real answers — including the parts that don't work perfectly.

**Pipeline:**

```
crawl (Firecrawl) → clean Markdown → chunk + BM25 index → retrieval (top-5, with sources) → answer
```

No vector database, no embeddings, no framework. Plain Python, runs on a
laptop — or a ~1.5 CPU / 6 GB RAM VM, which is what the video used.

---

## What it does

- **Scrape** one page through Firecrawl and get clean Markdown back
  (demo: the MDN Temporal overview → **65,057 chars** of Markdown).
- **Crawl** a whole docs section (demo: 20 MDN Temporal pages →
  **604,951 chars → 744 chunks** indexed).
- **Ask questions** against the crawled docs and get answers **with the
  source URLs they came from** — nothing is answered from thin air.
- Works **with or without an LLM key**:
  - Default: *extractive* answers — the best-matching sentences from the
    retrieved chunks, stitched together. Factually grounded, sometimes
    not pretty.
  - With `LLM_API_KEY` set: the retrieved chunks are handed to any
    OpenAI-compatible model to compose a fluent answer, citations kept.

## Quick start

### 1. Clone & install

```bash
git clone https://github.com/ptit9x/firecrawl-doc-qa-chatbot.git
cd firecrawl-doc-qa-chatbot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Requirements: Python 3.10+. Dependencies: `firecrawl-py`, `httpx`,
`readability-lxml`, `markdownify`, `rank_bm25`, `beautifulsoup4`
(the last two power the local fallback crawler and the index).

### 2. Get a free Firecrawl API key

1. Go to [firecrawl.dev](https://firecrawl.dev) and sign up (free tier:
   1,000 credits/month at the time of the video).
2. Finish the short onboarding — on the last step Firecrawl shows your
   **API key** (`fc-...`). Copy it. (In the dashboard it's under
   **API Keys**; the key is shown masked, e.g. `fc-1****fc71`.)
3. Export it — **never commit your key**:

```bash
export FIRECRAWL_API_URL=https://api.firecrawl.dev
export FIRECRAWL_API_KEY=fc-...your-key...
```

> The whole hands-on session in the video — 1 test scrape + a 20-page
> crawl — cost **21 credits**. Recording the terminal footage for the
> video cost another 21. You can re-run everything in this README many
> times before the free tier runs out.

### 3. Scrape one page

```bash
.venv/bin/python app/scrape_one.py https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal
```

Expected output (abridged):

```
Backend: firecrawl-sdk
Scraping https://developer.mozilla.org/.../Temporal ...
Title: Temporal - JavaScript | MDN
Markdown: 65057 chars
--- first lines ---
...
```

### 4. Crawl a docs section & build the index

```bash
.venv/bin/python app/crawl_site.py https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal --limit 20 --depth 2
```

```
Backend: firecrawl-sdk
Crawling https://... (limit=20, depth=2) ...
Crawled 20 pages
Indexed 744 chunks from 20 pages
Saved: data/corpus.json, data/index.pkl
```

Crawl **any** docs section the same way — just change the start URL,
`--limit` (max pages) and `--depth`.

### 5. Ask questions

```bash
.venv/bin/python app/ask.py "How do I create a Temporal.Instant from epoch milliseconds?"
.venv/bin/python app/ask.py            # interactive mode
.venv/bin/python app/web.py 8765       # tiny web UI at http://127.0.0.1:8765
```

Real answer from the demo corpus (extractive mode):

> **Q:** How do I create a Temporal.Instant from epoch milliseconds?
> **A:** Using Temporal.Instant.fromEpochMilliseconds … const instant =
> Temporal.Instant.fromEpochMilliseconds(0); // 1970-01-01T00:00:00Z …
> **Sources:** the exact `fromEpochMilliseconds` MDN page, first.

The 3 questions from the video, with honest verdicts, are in
[`demo-run-firecrawl.md`](demo-run-firecrawl.md). Terminal recordings of
the actual runs are in [`recordings/`](recordings/).

## How it works

| File | Role |
|---|---|
| `app/crawler.py` | Two backends behind one Firecrawl-shaped interface (`{url, title, markdown}`): `SdkBackend` = real Firecrawl via the official `firecrawl-py` SDK (v2 `.scrape` / `.crawl`, `only_main_content=True`); `LocalShimBackend` = fallback local crawler (httpx + readability + markdownify) used automatically when `FIRECRAWL_API_URL` is not set. |
| `app/scrape_one.py` | CLI: scrape a single page and preview the Markdown. |
| `app/crawl_site.py` | CLI: crawl a site section → `data/corpus.json` + builds the index. |
| `app/index.py` | Heading-aware chunking (~1,200 chars, 150 overlap) + BM25 index (`rank_bm25`), persisted to `data/index.pkl`. |
| `app/qa.py` | Retrieval (top-5 chunks) → answer. Extractive by default; LLM-composed if `LLM_API_KEY` is set. Sources are always returned. |
| `app/ask.py` | CLI Q&A (one-shot or interactive). |
| `app/web.py` | Minimal stdlib web UI on localhost. |
| `data/corpus.json` | The Firecrawl-crawled demo corpus (20 MDN Temporal pages). |
| `recordings/` | Screen recordings of the real terminal runs from the video (scrape / crawl / ask). |

### Optional: fluent answers with an LLM

```bash
export LLM_API_KEY=...                              # your key — never commit it
export LLM_BASE_URL=https://api.openai.com/v1       # any OpenAI-compatible endpoint
export LLM_MODEL=gpt-4o-mini
```

With a key set, `app/ask.py` switches from extractive stitching to
model-composed answers — the retrieved chunks are the only context, and
citations are still appended.

### No Firecrawl key? The fallback crawler

If `FIRECRAWL_API_URL` is not set, the demo runs on the local shim
(plain HTTP fetch → readability extraction → Markdown, breadth-first
crawl restricted to the start URL's path prefix). It works, but on the
same MDN section it extracted only **181,258 chars / 181 chunks** vs
Firecrawl's **604,951 chars / 744 chunks** — that gap is exactly what
the video measures. The shim run's notes are in
[`demo-run.md`](demo-run.md).

## Honest limits

- **Extractive answers are stitched sentences**, not prose: correct
  facts, occasional repetition and off-topic tail sentences. An LLM key
  fixes the fluency, not the retrieval.
- **BM25 is keyword retrieval** — great for API/docs questions with
  exact terms, weaker for paraphrased conceptual questions. Embeddings
  would be the next step.
- **The shim crawler reads server-rendered HTML only** — JavaScript-heavy
  docs sites extract poorly through it. Firecrawl handles those.
- Crawls are capped by `--limit`/`--depth` on purpose: be polite, and
  mind your credits (1 credit ≈ 1 page on the free plan).

## 🇻🇳 Tóm tắt tiếng Việt

Chatbot hỏi đáp tài liệu dựng trong video “Firecrawl hands-on” của kênh
**Lập trình là cuộc sống**: crawl website tài liệu bằng Firecrawl Cloud
(bản thật) → Markdown sạch → cắt đoạn + lập chỉ mục BM25 → hỏi đáp kèm
link nguồn. Chạy không cần LLM key (chế độ trích xuất), cắm thêm
`LLM_API_KEY` thì đáp án thành văn mượt. Toàn bộ số liệu trong video
(65.057 ký tự scrape, 20 trang crawl, 744 đoạn, 21 credits) đều tái hiện
được bằng các lệnh ở trên.

## License

MIT — do whatever you want, attribution appreciated. If you build
something with it, the channel would love to hear about it.
