"""End-to-end RAG pipeline: chunk -> index -> retrieve -> generate."""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import config
from .corpus import Chunk, Doc, chunk_corpus, load_corpus
from .generate import Answer, ExtractiveGenerator, LLMGenerator
from .retrieval import Hit, build_retriever
from .text import content_terms


@dataclass(frozen=True)
class Config:
    chunker: str = config.DEFAULT_CHUNKER
    retriever: str = config.DEFAULT_RETRIEVER
    k: int = config.DEFAULT_K
    add_header: bool = True
    exclude_superseded: bool = False
    max_per_doc: int = 0  # 0 = off; otherwise at most this many chunks per document in the top k
    generator: str = "extractive"  # or "llm"
    tau: float | None = None  # None -> tuned value from rag/tuned.json

    def label(self) -> str:
        extras = []
        if not self.add_header:
            extras.append("no-header")
        if self.exclude_superseded:
            extras.append("no-superseded")
        if self.max_per_doc:
            extras.append(f"cap{self.max_per_doc}")
        return "/".join([self.chunker, self.retriever, f"k{self.k}", *extras])


@dataclass
class Result:
    question: str
    answer: Answer
    hits: list[Hit]
    contexts: list[Chunk] = field(default_factory=list)


class RAG:
    def __init__(self, docs_dir: str | Path = config.DOCS_DIR, cfg: Config = Config(), docs: list[Doc] | None = None,
                 llm: LLMGenerator | None = None):
        self.cfg = cfg
        self.docs = docs if docs is not None else load_corpus(docs_dir)
        self.chunks = chunk_corpus(self.docs, cfg.chunker)
        self.index = build_retriever(cfg.retriever, self.chunks, cfg.add_header, cfg.exclude_superseded)
        df: Counter = Counter()
        for c in self.chunks:
            df.update(set(content_terms(c.index_text(True))))
        n = len(self.chunks)
        self.idf = {t: math.log(1 + n / d) for t, d in df.items()}
        if cfg.generator == "llm":
            self.generator = llm or LLMGenerator()
        else:
            self.generator = ExtractiveGenerator(self.idf, cfg.tau if cfg.tau is not None else config.load_tau())

    def retrieve(self, question: str, k: int | None = None) -> list[Hit]:
        k = k or self.cfg.k
        cap = self.cfg.max_per_doc
        if not cap:
            return self.index.search(question, k)
        out: list[Hit] = []
        per_doc: Counter = Counter()
        for hit in self.index.search(question, max(5 * k, 25)):
            if per_doc[hit.chunk.doc_id] < cap:
                per_doc[hit.chunk.doc_id] += 1
                out.append(Hit(hit.chunk, hit.score, len(out) + 1))
            if len(out) == k:
                break
        return out

    def ask(self, question: str) -> Result:
        hits = self.retrieve(question)
        answer = self.generator.generate(question, hits)
        return Result(question, answer, hits, [h.chunk for h in hits])

    def with_config(self, **changes) -> "RAG":
        return RAG(cfg=replace(self.cfg, **changes), docs=self.docs)
