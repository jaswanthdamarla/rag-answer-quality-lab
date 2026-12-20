"""Ask one question from the terminal:  python -m rag.cli "How many days of annual leave do I get?" """
from __future__ import annotations

import argparse
from dataclasses import replace

from .metrics import faithfulness
from .pipeline import RAG, Config


def main() -> None:
    ap = argparse.ArgumentParser(description="Ask the document set a question.")
    ap.add_argument("question")
    ap.add_argument("--retriever", default=Config.retriever, choices=["bm25", "tfidf", "lsa", "hybrid"])
    ap.add_argument("--chunker", default=Config.chunker)
    ap.add_argument("-k", type=int, default=Config.k)
    ap.add_argument("--generator", default="extractive", choices=["extractive", "llm"])
    ap.add_argument("--exclude-superseded", action="store_true", help="never retrieve documents marked SUPERSEDED")
    args = ap.parse_args()

    rag = RAG(cfg=replace(Config(), retriever=args.retriever, chunker=args.chunker, k=args.k, generator=args.generator,
                          exclude_superseded=args.exclude_superseded))
    res = rag.ask(args.question)
    print(f"\nQ: {res.question}\nA: {res.answer.text}\n")
    score, checks = faithfulness(res.answer.text, [c.text for c in res.contexts])
    print("faithfulness:", "n/a (abstained)" if score is None else f"{score:.2f}")
    for c in checks:
        if not c.supported:
            print(f"  unsupported claim: {c.claim!r} ({c.reason})")
    print("\nretrieved chunks:")
    for h in res.hits:
        print(f"  {h.rank}. {h.chunk.chunk_id:<34} score={h.score:.3f}  {h.chunk.title} > {h.chunk.section or 'text'}")


if __name__ == "__main__":
    main()
