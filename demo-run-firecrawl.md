# Demo run — REAL Firecrawl Cloud — 2026-12-01

- **Crawler backend that actually ran:** Firecrawl Cloud (`https://api.firecrawl.dev`, v2 API)
  via the official `firecrawl-py` SDK (4.59.0). Henry provided a free-tier API key
  in chat on 2026-12-01; the key value is NOT stored in this repo — it was used
  transiently via environment variables only.
- **Key verification:** single scrape of the MDN Temporal overview first:
  HTTP 200, success=true, 65,057 chars of Markdown, title "Temporal - JavaScript | MDN".
- **Code fix required:** the SDK shipped in `.venv` (4.59.0) no longer exposes the
  old `FirecrawlApp.scrape_url/crawl_url` (v1) API the demo was written against.
  `app/crawler.py::SdkBackend` now uses the unified `Firecrawl` client
  (`.scrape` / `.crawl`, `only_main_content=True`), with a v1 fallback.
- **Crawl:** same target as the shim run — MDN Temporal section, limit 20, depth 2.
  Result: **20 pages, 604,951 chars of Markdown, 744 chunks** indexed (BM25).
  Comparison, shim run earlier the same day: 20 pages, 181,258 chars, 181 chunks.
  Firecrawl's Markdown is ~3.3× longer per page (fuller page content incl. more
  sections/examples), which is why the chunk count grows ~4×.
  The shim corpus/index are preserved in `data/backup-shim-2026-12-01/`.
- **Credits (FACT, from the API's credit-usage endpoint after the run):**
  1,025 credits visible in Henry's onboarding video → **1,004 remaining** after
  this session. Usage = 21 credits = 1 test scrape + 20 crawl pages. Plan credits
  1,000, billing period ends 2027-01-01.
- **Answer mode:** extractive (no LLM key set) — same as the shim run, so the
  comparison below is crawler-only.
- **Raw verbatim output:** `firecrawl-qa-raw.txt`.

---

## Q1: What is Temporal in JavaScript and can you use it with the new operator?

Answer opens with the exact key fact: "You cannot use it with the new operator
or invoke the Temporal object as a function." — same correct lead as the shim run,
with similar extractive noise afterwards (a stray ZonedDateTime offset sentence
and a truncated URL tail in one sentence).

**Verdict: RIGHT on the key fact** — comparable to the shim run.

## Q2: What is the difference between Temporal.PlainDate and Temporal.ZonedDateTime?

Answer now leads with MDN's own grouping (time-point classes vs the "Plain"
time-zone-unaware classes) and still carries the ZonedDateTime "bridge between
an exact time and a wall-clock time / only time zone-aware class" sentences.

**Verdict: MOSTLY RIGHT, slightly better than the shim run** — the Plain side is
now framed by the grouping sentence, though a crisp one-line PlainDate definition
is still not surfaced. Nothing false.

## Q3: How do I create a Temporal.Instant from epoch milliseconds?

Answer leads with the worked example itself:
`Temporal.Instant.fromEpochMilliseconds(0)` → `1970-01-01T00:00:00Z`, plus the
Vostok 1 and STS-1 examples, sourced from the exact `fromEpochMilliseconds` page.

**Verdict: RIGHT** — same as the shim run, with a cleaner lead example.

---

## Bottom line

The pipeline now runs end-to-end on **real Firecrawl Cloud**, not the substitute
crawler: scrape verified, 20-page crawl verified, index rebuilt, and all 3 test
questions re-answered from the Firecrawl corpus with sources. Answer quality is
on par with (Q2 slightly better than) the shim run; the remaining roughness is
the extractive answer mode, which only an LLM key would change — a separate,
still-open decision.
