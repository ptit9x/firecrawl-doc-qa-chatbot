"""Ask a question against the built index.

Usage:
    python ask.py "your question"
    python ask.py            # interactive loop
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from index import Index  # noqa: E402
from qa import answer_question  # noqa: E402

DATA = Path(__file__).parent.parent / "data"


def show(result: dict) -> None:
    print(f"\nQ: {result['question']}")
    print(f"A [{result.get('mode', 'extractive')}]: {result['answer']}")
    print("Sources:")
    for s in result["sources"]:
        print(f"  - {s}")


def main() -> None:
    idx = Index.load(DATA / "index.pkl")
    if len(sys.argv) > 1:
        show(answer_question(idx, " ".join(sys.argv[1:])))
        return
    print("Interactive mode — empty line or Ctrl-C to quit.")
    while True:
        try:
            q = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            break
        show(answer_question(idx, q))


if __name__ == "__main__":
    main()
