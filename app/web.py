"""Tiny local web UI (stdlib only). Run: python web.py [port]"""

from __future__ import annotations

import html
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).parent))

from index import Index  # noqa: E402
from qa import answer_question  # noqa: E402

DATA = Path(__file__).parent.parent / "data"
IDX = Index.load(DATA / "index.pkl")

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>Firecrawl Q&A Demo</title></head><body style="font-family:sans-serif;max-width:720px;margin:2em auto">
<h1>📄 Document Q&A (Firecrawl pipeline demo)</h1>
<form method="get" action="/ask"><input name="q" size="70" placeholder="Ask about the crawled docs…">
<button>Ask</button></form>{body}</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        body = ""
        if parsed.path == "/ask":
            q = parse_qs(parsed.query).get("q", [""])[0]
            if q:
                r = answer_question(IDX, q)
                srcs = "".join(f'<li><a href="{html.escape(s)}">{html.escape(s)}</a></li>' for s in r["sources"])
                body = f"<h3>{html.escape(q)}</h3><p>{html.escape(r['answer'])}</p><p>Sources:</p><ul>{srcs}</ul>"
        out = PAGE.format(body=body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Serving on http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
