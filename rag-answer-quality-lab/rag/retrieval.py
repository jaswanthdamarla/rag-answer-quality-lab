"""Retrievers. All of them are offline and deterministic (no model downloads).

bm25    classic Okapi BM25 over stemmed terms
tfidf   cosine similarity over TF-IDF unigram+bigram vectors
lsa     TF-IDF followed by truncated SVD (latent semantic analysis): the "semantic" baseline
hybrid  reciprocal rank fusion of bm25 and lsa
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize as l2_normalize

from .corpus import Chunk
from .text import content_terms

RETRIEVERS = ("bm25", "tfidf", "lsa", "hybrid")


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    rank: int  # 1-based


def _analyzer(text: str) -> list[str]:
    terms = content_terms(text)
    return terms + [f"{a}_{b}" for a, b in zip(terms, terms[1:])]


class _Index:
    """Base class: subclasses implement scores(query) -> one float per chunk."""

    def __init__(self, chunks: list[Chunk], add_header: bool, exclude_superseded: bool):
        self.chunks = chunks
        self.add_header = add_header
        self.texts = [c.index_text(add_header) for c in chunks]
        self.mask = np.array([exclude_superseded and c.superseded for c in chunks])

    def scores(self, query: str) -> np.ndarray:  # pragma: no cover - interface
        raise NotImplementedError

    def search(self, query: str, k: int = 5) -> list[Hit]:
        s = self.scores(query).astype(float)
        s[self.mask] = -np.inf
        order = sorted(range(len(s)), key=lambda i: (-s[i], i))
        order = [i for i in order if np.isfinite(s[i])][:k]
        return [Hit(self.chunks[i], float(s[i]), r + 1) for r, i in enumerate(order)]


class BM25Index(_Index):
    def __init__(self, chunks, add_header=True, exclude_superseded=False, k1=1.5, b=0.75):
        super().__init__(chunks, add_header, exclude_superseded)
        self.k1, self.b = k1, b
        self.tf = [Counter(content_terms(t)) for t in self.texts]
        self.len = np.array([sum(c.values()) for c in self.tf], dtype=float)
        self.avg = float(self.len.mean()) if len(self.len) else 1.0
        df: Counter = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def scores(self, query: str) -> np.ndarray:
        q = set(content_terms(query))
        out = np.zeros(len(self.chunks))
        for i, tf in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
            for t in q:
                f = tf.get(t, 0)
                if f:
                    out[i] += self.idf[t] * f * (self.k1 + 1) / (f + norm)
        return out


class TfidfIndex(_Index):
    def __init__(self, chunks, add_header=True, exclude_superseded=False):
        super().__init__(chunks, add_header, exclude_superseded)
        self.vec = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
        self.matrix = self.vec.fit_transform(self.texts)

    def scores(self, query: str) -> np.ndarray:
        return (self.matrix @ self.vec.transform([query]).T).toarray().ravel()


class LSAIndex(_Index):
    def __init__(self, chunks, add_header=True, exclude_superseded=False, dims=64):
        super().__init__(chunks, add_header, exclude_superseded)
        self.vec = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
        tfidf = self.vec.fit_transform(self.texts)
        n = max(1, min(dims, tfidf.shape[0] - 1, tfidf.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=n, random_state=0)
        self.matrix = l2_normalize(self.svd.fit_transform(tfidf))

    def scores(self, query: str) -> np.ndarray:
        q = l2_normalize(self.svd.transform(self.vec.transform([query])))
        return (self.matrix @ q.T).ravel()


class HybridIndex(_Index):
    def __init__(self, chunks, add_header=True, exclude_superseded=False, rrf_k=60):
        super().__init__(chunks, add_header, exclude_superseded)
        self.parts = [BM25Index(chunks, add_header, exclude_superseded), LSAIndex(chunks, add_header, exclude_superseded)]
        self.rrf_k = rrf_k

    def scores(self, query: str) -> np.ndarray:
        fused = np.zeros(len(self.chunks))
        for part in self.parts:
            s = part.scores(query)
            order = sorted(range(len(s)), key=lambda i: (-s[i], i))
            for rank, i in enumerate(order, start=1):
                fused[i] += 1.0 / (self.rrf_k + rank)
        return fused


def build_retriever(name: str, chunks: list[Chunk], add_header: bool = True, exclude_superseded: bool = False) -> _Index:
    table = {"bm25": BM25Index, "tfidf": TfidfIndex, "lsa": LSAIndex, "hybrid": HybridIndex}
    if name not in table:
        raise ValueError(f"unknown retriever {name!r}; choose from {', '.join(RETRIEVERS)}")
    return table[name](chunks, add_header=add_header, exclude_superseded=exclude_superseded)
