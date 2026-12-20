"""Answer generators.

ExtractiveGenerator  default; offline; copies the best-matching sentence(s) from retrieved chunks and
                     abstains when the question is poorly covered. Faithful by construction, so it isolates
                     *retrieval* quality and makes the eval harness verifiable without any API key.
LLMGenerator         optional; Gemini, OpenAI or Anthropic over plain HTTPS (urllib, no SDK). Responses are
                     cached on disk so evals are repeatable and cheap to re-run.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .retrieval import Hit
from .text import content_terms, normalize, split_sentences

ABSTAIN_TEXT = "I could not find this in the documents."


def is_abstention(text: str) -> bool:
    low = normalize(text)
    return low.startswith("i could not find") or "could not find this in the documents" in low


@dataclass
class Answer:
    text: str
    abstained: bool
    citations: list[str] = field(default_factory=list)
    debug: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- extractive
class ExtractiveGenerator:
    def __init__(self, idf: dict[str, float], tau: float, max_sentences: int = 2, second_ratio: float = 0.7,
                 rank_prior: float = 0.03):
        self.idf = idf
        self.default_idf = max(idf.values()) if idf else 1.0  # unseen terms are the most specific terms
        self.tau, self.max_sentences, self.second_ratio, self.rank_prior = tau, max_sentences, second_ratio, rank_prior

    def _weight(self, term: str) -> float:
        return self.idf.get(term, self.default_idf)

    def generate(self, question: str, hits: list[Hit]) -> Answer:
        q_terms = set(content_terms(question))
        total = sum(self._weight(t) for t in q_terms)
        if not q_terms or not hits or total == 0:
            return Answer(ABSTAIN_TEXT, True, debug={"reason": "no query terms or no hits"})
        cands = []  # (coverage, score, sentence, chunk)
        for hit in hits:
            header_terms = set(content_terms(f"{hit.chunk.title} {hit.chunk.section}"))
            for sent in split_sentences(hit.chunk.text):
                if sent.startswith("Status:") or len(sent.split()) < 3:
                    continue
                s_terms = set(content_terms(sent))
                cov = sum(self._weight(t) * (1.0 if t in s_terms else 0.5 if t in header_terms else 0.0)
                          for t in q_terms) / total
                cands.append((cov, cov + self.rank_prior / hit.rank, sent, hit.chunk))
        if not cands:
            return Answer(ABSTAIN_TEXT, True, debug={"reason": "no sentences"})
        cands.sort(key=lambda c: -c[1])
        best_cov = cands[0][0]
        if best_cov < self.tau:
            return Answer(ABSTAIN_TEXT, True, debug={"reason": "below tau", "best_coverage": round(best_cov, 3)})
        picked = [cands[0]]
        for cand in cands[1:]:
            if len(picked) >= self.max_sentences:
                break
            if cand[0] >= self.second_ratio * best_cov and all(cand[2] != p[2] for p in picked):
                picked.append(cand)
        order = {h.chunk.chunk_id: h.rank for h in hits}
        picked.sort(key=lambda c: order[c[3].chunk_id])
        text = " ".join(f"{c[2]} [{c[3].chunk_id}]" for c in picked)
        return Answer(text, False, [c[3].chunk_id for c in picked], {"best_coverage": round(best_cov, 3)})


# --------------------------------------------------------------------------- LLM
PROMPT = """You answer questions about a company's internal documents.
Use ONLY the numbered context passages below. If they do not contain the answer, reply with exactly:
{abstain}
Otherwise answer in one to three short sentences and cite the passages you used like [1] or [2][3].
Do not use outside knowledge. Do not guess.

Context:
{context}

Question: {question}
Answer:"""

DEFAULT_MODELS = {"gemini": "gemini-2.5-flash", "openai": "gpt-4o-mini", "anthropic": "claude-haiku-5-5"}
Transport = Callable[[str, dict, dict], dict]


def _http_post(url: str, headers: dict, payload: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"LLM API error {err.code}: {err.read().decode()[:300]}") from None


def detect_provider() -> str | None:
    forced = os.environ.get("LLM_PROVIDER")
    if forced:
        return forced
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return None


class LLMGenerator:
    def __init__(self, provider: str | None = None, model: str | None = None, transport: Transport | None = None,
                 cache_dir: str | Path | None = ".cache/llm"):
        self.provider = provider or detect_provider()
        if self.provider not in DEFAULT_MODELS:
            raise RuntimeError("No LLM configured. Set GEMINI_API_KEY, OPENAI_API_KEY or ANTHROPIC_API_KEY "
                               "(optionally LLM_PROVIDER / LLM_MODEL), or use --generator extractive.")
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODELS[self.provider]
        self.transport = transport or _http_post
        self.cache_dir = Path(cache_dir) if cache_dir else None

    @staticmethod
    def build_prompt(question: str, hits: list[Hit]) -> str:
        context = "\n".join(f"[{i}] ({h.chunk.title} > {h.chunk.section or 'text'}) {h.chunk.text}" for i, h in enumerate(hits, 1))
        return PROMPT.format(abstain=ABSTAIN_TEXT, context=context, question=question)

    def _call(self, prompt: str) -> str:
        if self.provider == "gemini":
            key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={key}"
            data = self.transport(url, {}, {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}})
            return data["candidates"][0]["content"]["parts"][0]["text"]
        if self.provider == "openai":
            data = self.transport("https://api.openai.com/v1/chat/completions",
                                  {"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"},
                                  {"model": self.model, "temperature": 0, "messages": [{"role": "user", "content": prompt}]})
            return data["choices"][0]["message"]["content"]
        data = self.transport("https://api.anthropic.com/v1/messages",
                              {"x-api-key": os.environ.get("ANTHROPIC_API_KEY", ""), "anthropic-version": "2023-06-01"},
                              {"model": self.model, "max_tokens": 300, "temperature": 0,
                               "messages": [{"role": "user", "content": prompt}]})
        return data["content"][0]["text"]

    def generate(self, question: str, hits: list[Hit]) -> Answer:
        prompt = self.build_prompt(question, hits)
        cache_file = None
        if self.cache_dir:
            digest = hashlib.sha256(f"{self.provider}|{self.model}|{prompt}".encode()).hexdigest()[:24]
            cache_file = self.cache_dir / f"{digest}.json"
            if cache_file.exists():
                text = json.loads(cache_file.read_text())["text"]
            else:
                text = self._call(prompt).strip()
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(json.dumps({"text": text}))
        else:
            text = self._call(prompt).strip()
        if is_abstention(text):
            return Answer(ABSTAIN_TEXT, True, debug={"model": self.model})
        cited = []
        for i, h in enumerate(hits, 1):
            if f"[{i}]" in text:
                cited.append(h.chunk.chunk_id)
        return Answer(text, False, cited, {"model": self.model, "provider": self.provider})
