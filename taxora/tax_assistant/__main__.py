"""CLI: python -m taxora.tax_assistant "question" [--ollama] [--serve PORT]"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from taxora.tax_assistant.answer import Assistant
from taxora.tax_assistant.api import make_server
from taxora.tax_assistant.corpus import build_corpus
from taxora.tax_assistant.ollama_adapter import DEFAULT_MODEL, DEFAULT_URL, OllamaAdapter
from taxora.tax_assistant.retrieval import Index

REPO_ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m taxora.tax_assistant", description=__doc__)
    p.add_argument("question", nargs="?", help="question to answer from the indexed official sources")
    p.add_argument("--references-dir", type=Path, default=REPO_ROOT / "references")
    p.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data")
    p.add_argument("--ollama", action="store_true", help="use the local Ollama model (default off)")
    p.add_argument("--ollama-url", default=DEFAULT_URL, help="must be a localhost URL")
    p.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name")
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    p.add_argument("--serve", type=int, metavar="PORT", help="run the read-only API on 127.0.0.1:PORT")
    p.add_argument("--status", action="store_true", help="print source inventory and exit")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    corpus = build_corpus(args.references_dir, args.data_dir)
    if args.status:
        for rec in corpus.report:
            print(f"{rec.status:14} {rec.source_id}  {rec.reason}")
        print(f"passages indexed: {len(corpus.chunks)}")
        return 0

    adapter = OllamaAdapter(base_url=args.ollama_url, model=args.model, enabled=args.ollama)
    assistant = Assistant(Index(corpus.chunks), adapter=adapter, top_k=args.top_k)

    if args.serve is not None:
        server = make_server(assistant, "127.0.0.1", args.serve, model_enabled=args.ollama)
        print(f"read-only assistant API on http://127.0.0.1:{server.server_address[1]}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0

    if not args.question:
        print("error: give a question or --serve PORT", file=sys.stderr)
        return 2
    result = assistant.answer(args.question)
    if args.json:
        print(json.dumps({
            "status": result.status, "text": result.text,
            "citations": [c.render() for c in result.citations], "notice": result.notice,
        }, indent=2))
    else:
        print(result.text)
        if result.citations and result.status != "no_hit":
            print("\nSources:")
            for c in result.citations:
                print("  " + c.render())
        if result.notice:
            print("\n" + result.notice)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
