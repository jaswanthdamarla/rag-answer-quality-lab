"""Loading markdown documents and splitting them into chunks.

Chunker specs (strings, so they can be used as experiment grid keys):
  fixed-<words>-<overlap>   naive sliding word window over the whole document (ignores headings)
  section-<words>           heading-aware: sentences are packed inside a section, never across sections
  sent-<n>                  overlapping windows of n sentences (stride 1) inside a section
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .text import split_sentences


@dataclass(frozen=True)
class Doc:
    doc_id: str
    title: str
    status: str
    sections: tuple[tuple[str, str], ...]  # (heading, body)

    @property
    def superseded(self) -> bool:
        return self.status.upper().startswith("SUPERSEDED")

    @property
    def full_text(self) -> str:
        parts = [self.title, self.status]
        for heading, body in self.sections:
            parts.append(heading)
            parts.append(body)
        return "\n".join(p for p in parts if p)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    text: str
    position: int
    superseded: bool

    def index_text(self, with_header: bool) -> str:
        return f"{self.title}. {self.section}. {self.text}" if with_header else self.text


def load_corpus(path: str | Path) -> list[Doc]:
    docs: list[Doc] = []
    for file in sorted(Path(path).glob("*.md")):
        raw = file.read_text(encoding="utf-8")
        title, status = file.stem, ""
        sections: list[tuple[str, str]] = []
        heading, buf = "Overview", []
        for line in raw.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                if "".join(buf).strip():
                    sections.append((heading, "\n".join(buf).strip()))
                heading, buf = line[3:].strip(), []
            elif line.startswith("Status:"):
                status = line[len("Status:"):].strip()
            else:
                buf.append(line)
        if "".join(buf).strip():
            sections.append((heading, "\n".join(buf).strip()))
        docs.append(Doc(file.stem, title, status, tuple(sections)))
    if not docs:
        raise FileNotFoundError(f"no .md documents found in {path}")
    return docs


def _make(doc: Doc, section: str, text: str, i: int) -> Chunk:
    return Chunk(f"{doc.doc_id}#{i}", doc.doc_id, doc.title, section, text.strip(), i, doc.superseded)


def _chunk_fixed(doc: Doc, size: int, overlap: int) -> list[Chunk]:
    words = doc.full_text.split()
    step = max(1, size - overlap)
    chunks, start = [], 0
    while start < len(words):
        window = words[start:start + size]
        chunks.append(_make(doc, "", " ".join(window), len(chunks)))
        if start + size >= len(words):
            break
        start += step
    return chunks


def _chunk_section(doc: Doc, max_words: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading, body in doc.sections:
        current: list[str] = []
        count = 0
        for sent in split_sentences(body):
            n = len(sent.split())
            if current and count + n > max_words:
                chunks.append(_make(doc, heading, " ".join(current), len(chunks)))
                current, count = [], 0
            current.append(sent)
            count += n
        if current:
            chunks.append(_make(doc, heading, " ".join(current), len(chunks)))
    return chunks


def _chunk_sentences(doc: Doc, n: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading, body in doc.sections:
        sents = split_sentences(body)
        if len(sents) <= n:
            chunks.append(_make(doc, heading, " ".join(sents), len(chunks)))
            continue
        for i in range(len(sents) - n + 1):
            chunks.append(_make(doc, heading, " ".join(sents[i:i + n]), len(chunks)))
    return chunks


def chunk_document(doc: Doc, spec: str) -> list[Chunk]:
    kind, *args = spec.split("-")
    try:
        nums = [int(a) for a in args]
    except ValueError:
        raise ValueError(f"bad chunker spec {spec!r}") from None
    if kind == "fixed" and len(nums) == 2:
        return _chunk_fixed(doc, nums[0], nums[1])
    if kind == "section" and len(nums) == 1:
        return _chunk_section(doc, nums[0])
    if kind == "sent" and len(nums) == 1:
        return _chunk_sentences(doc, nums[0])
    raise ValueError(f"bad chunker spec {spec!r}; use fixed-<w>-<overlap>, section-<w> or sent-<n>")


def chunk_corpus(docs: list[Doc], spec: str) -> list[Chunk]:
    return [c for d in docs for c in chunk_document(d, spec)]
