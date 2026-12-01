# Firecrawl Q&A Chatbot — Demo

An end-to-end, runnable demo of the document-Q&A pipeline:

**crawl → clean Markdown → chunk + index → retrieval with sources → answer**

Runs with **no API key**. Built and verified on a small Ubuntu VM
(~1.5 shared CPU, 6 GB RAM) on 2026-12-01.

**Update 2026-12-01 (later):** the pipeline has now also run end-to-end on
**real Firecrawl Cloud** — Henry provided a free-tier key (used transiently,
never stored here), the SDK backend was updated for firecrawl-py 4.59
(`Firecrawl.scrape/.crawl`), the MDN Temporal section was re-crawled
(20 pages, 744 chunks), and the 3 test questions were re-run.
See `demo-run-firecrawl.md`. The corpus/index currently in `data/` are the
Firecrawl ones; the earlier shim versions are in `data/backup-shim-2026-12-01/`.

## Which crawler backend actually ran — honestly

The pipeline is written against the **Firecrawl interface**: every backend
returns documents shaped like Firecrawl's (`{url, title, markdown}`), and
if `FIRECRAWL_API_URL` is set, the app talks to a real Firecrawl through
the **official `firecrawl-py` SDK** (`app/crawler.py::SdkBackend`).

On this VM, real Firecrawl could not run:

- `docker` / `docker compose`: **not installed** → the self-hosted
  Firecrawl stack (API + Redis + Playwright service) cannot be brought up.
- From-source: Redis/RabbitMQ are **not installed**, and the stack's
  services would not fit in this VM's free RAM (~600 MB free at build time).

So the demo ran on the fallback, `LocalShimBackend`: plain HTTP fetch
(httpx) → main-content extraction (readability) → Markdown (markdownify),
with a breadth-first crawl restricted to the start URL's path prefix.
**The Markdown in `data/corpus.json` was produced by this shim, not by
Firecrawl.** Everything downstream (chunking, BM25 index, retrieval,
extractive answers, citations) is backend-agnostic and identical either
way; point `FIRECRAWL_API_URL` at a real Firecrawl and the same code uses
it instead.

Verification evidence:

- Single-page scrape of the MDN Temporal overview returned **15,974 chars**
  of clean Markdown (title "Temporal - JavaScript | MDN"), starting with
  the page's real first paragraph.
- Full crawl: **20 pages, 181 chunks** — per-page log and character counts
  are reproducible by re-running `app/crawl_site.py`.

## Architecture

```
app/crawler.py     Backend interface: SdkBackend (real Firecrawl via
                   firecrawl-py) | LocalShimBackend (default here)
app/crawl_site.py  CLI: crawl a site section -> data/corpus.json + index
app/index.py       Heading-aware chunking (~1200 chars) + BM25 index,
                   persisted to data/index.pkl
app/qa.py          Retrieval (top-5 chunks) -> answer:
                     - default: EXTRACTIVE — best-matching sentences from
                       the chunks, lightly stitched, sources always shown
                     - if LLM_API_KEY is set: composed answer from an
                       OpenAI-compatible endpoint, still with citations
app/ask.py         CLI Q&A (one-shot or interactive)
app/web.py         Tiny stdlib web UI on 127.0.0.1
data/corpus.json   The crawled documents (url, title, markdown)
data/index.pkl     Persisted BM25 index
demo-run.md        3 real questions with verbatim outputs + verdicts
```

Corpus used for the demo: the **MDN Temporal documentation** section
(20 pages: Temporal overview + PlainDate, PlainDateTime, ZonedDateTime,
Duration, Instant, Now, …).

## Run it

```bash
cd ~/workspace/firecrawl-chatbot-demo
.venv/bin/python app/ask.py "How do I create a Temporal.Instant from epoch milliseconds?"
.venv/bin/python app/ask.py            # interactive
.venv/bin/python app/web.py 8765       # web UI at http://127.0.0.1:8765
```

Re-crawl / crawl something else:

```bash
.venv/bin/python app/crawl_site.py <start_url> --limit 20 --depth 2
```

Rebuild from scratch:

```bash
python3 -m venv .venv
.venv/bin/pip install httpx readability-lxml markdownify rank_bm25 firecrawl-py
```

## Adding an LLM API key later (optional)

Nothing requires a key. When one is present, answers switch from
extractive stitching to model-composed (sources still appended):

```bash
export LLM_API_KEY=...            # your key — never commit it
export LLM_BASE_URL=https://api.openai.com/v1   # any OpenAI-compatible API
export LLM_MODEL=gpt-4o-mini
```

## Using a real Firecrawl

```bash
export FIRECRAWL_API_URL=http://localhost:3002   # self-hosted Firecrawl
# or the cloud: FIRECRAWL_API_URL=https://api.firecrawl.dev + FIRECRAWL_API_KEY=fc-...
```

Then `app/crawl_site.py` uses the official SDK path unchanged.

## Known limits on this VM

- **No Docker, ~600 MB free RAM** — self-hosted Firecrawl (and any local
  LLM / embedding model of useful size) is not realistic here; that's why
  retrieval is BM25 (pure CPU, tiny footprint) rather than embeddings.
- **Extractive answers are stitched sentences**, not prose: correct facts
  with occasional repetition and off-topic tail sentences (see the honest
  per-question verdicts in `demo-run.md`). Code samples lose punctuation
  formatting in extractive mode.
- The shim fetches server-rendered HTML only — JavaScript-heavy sites
  (e.g. Mintlify docs) may extract poorly; a real Firecrawl (or the
  Chrome Headless Shell on this VM) handles those better.
- The crawl is restricted to the start URL's path prefix and a page cap,
  by design, to keep runs small on this hardware.
- VM egress goes through a TLS-intercepting proxy; the shim reads the
  proxy + CA from the environment (`HTTPS_PROXY`, `SSL_CERT_FILE`).
