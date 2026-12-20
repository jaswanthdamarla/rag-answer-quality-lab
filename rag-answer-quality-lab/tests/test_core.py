import json
import threading
import urllib.request

import pytest

from eval.validate_dataset import validate
from rag import config
from rag.app import serve
from rag.corpus import chunk_corpus, load_corpus
from rag.generate import ABSTAIN_TEXT, LLMGenerator, is_abstention
from rag.metrics import answer_metrics, faithfulness, retrieval_metrics
from rag.pipeline import RAG, Config
from rag.retrieval import RETRIEVERS
from rag.text import contains_phrase, normalize, split_claims, split_sentences, stem


@pytest.fixture(scope="module")
def docs():
    return load_corpus(config.DOCS_DIR)


# ---------------------------------------------------------------- text
def test_phrase_matching_respects_token_boundaries():
    assert contains_phrase("a 5% canary", "5%")
    assert not contains_phrase("uptime of 95%", "5%")
    assert contains_phrase("allowance is $60 per day", "$60")
    assert not contains_phrase("limit is $600", "$60")
    assert contains_phrase("allows 6,000 requests", "6000")
    assert normalize("  Spend  $5,000 \n now ") == "spend $5000 now"


def test_stemmer_collapses_inflections():
    assert stem("rules") == stem("rule")
    assert stem("retries") == stem("retry")
    assert stem("approved") == stem("approve")
    assert stem("access") == "access"


def test_claims_split_at_sentences_and_citations():
    assert len(split_sentences("One thing. Two things.")) == 2
    assert split_claims("Alpha beta gamma [doc#1] Delta epsilon [doc#2]") == ["Alpha beta gamma", "Delta epsilon"]


# ---------------------------------------------------------------- dataset and corpus
def test_dataset_is_valid_and_large_enough(docs):
    assert len(docs) >= 20
    assert validate() == []


@pytest.mark.parametrize("spec", ["fixed-40-10", "fixed-160-40", "section-120", "sent-2"])
def test_chunkers_produce_unique_nonempty_chunks(docs, spec):
    chunks = chunk_corpus(docs, spec)
    assert chunks and all(c.text for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_section_chunks_never_cross_sections(docs):
    by_doc = {d.doc_id: d for d in docs}
    for c in chunk_corpus(docs, "section-120"):
        body = dict(by_doc[c.doc_id].sections)[c.section]
        assert c.text.split()[0] in body


def test_bad_chunker_spec_is_rejected(docs):
    with pytest.raises(ValueError):
        chunk_corpus(docs, "banana-3")


def test_superseded_flag_comes_from_status_line(docs):
    flags = {d.doc_id: d.superseded for d in docs}
    assert flags["travel-policy-2023"] and not flags["travel-policy-2025"]


# ---------------------------------------------------------------- retrieval and pipeline
@pytest.mark.parametrize("name", RETRIEVERS)
def test_every_retriever_finds_the_leave_policy(docs, name):
    rag = RAG(cfg=Config(retriever=name), docs=docs)
    assert rag.retrieve("How many days of paid annual leave do employees receive?")[0].chunk.doc_id == "leave-policy"


def test_exclude_superseded_and_cap(docs):
    q = "What is the nightly hotel cap in most cities?"
    assert "travel-policy-2023" in {h.chunk.doc_id for h in RAG(cfg=Config(), docs=docs).retrieve(q)}
    only_current = RAG(cfg=Config(exclude_superseded=True), docs=docs).retrieve(q)
    assert "travel-policy-2023" not in {h.chunk.doc_id for h in only_current}
    capped = RAG(cfg=Config(max_per_doc=1, k=3), docs=docs).retrieve(q)
    assert len({h.chunk.doc_id for h in capped}) == len(capped)


def test_end_to_end_answer_and_abstention(docs):
    rag = RAG(cfg=Config(tau=0.4), docs=docs)
    res = rag.ask("How many days of annual leave do full-time employees get?")
    assert "24 days" in res.answer.text and not res.answer.abstained
    assert res.answer.citations
    assert rag.ask("Who is the CEO of Tidewell?").answer.abstained


# ---------------------------------------------------------------- metrics
def test_retrieval_metrics_by_hand(docs):
    rag = RAG(cfg=Config(), docs=docs)
    q = {"gold_docs": ["leave-policy"], "evidence": ["24 days of paid annual leave"]}
    m = retrieval_metrics(q, rag.retrieve("annual leave days", 5))
    assert m["hit@1"] == 1.0 and m["evidence@1"] == 1.0 and m["mrr"] == 1.0
    miss = retrieval_metrics({"gold_docs": ["okr-process"], "evidence": ["nonexistent phrase"]}, rag.retrieve("annual leave days", 5))
    assert miss["evidence@5"] == 0.0


CTX = ["Hotel stays are capped at $220 per night in most cities. Alcohol is not reimbursable except at pre-approved client events."]


def test_faithfulness_accepts_support_and_flags_corruptions():
    assert faithfulness("Hotel stays are capped at $220 per night in most cities.", CTX)[0] == 1.0
    assert faithfulness("Hotel stays are capped at $250 per night in most cities.", CTX)[0] == 0.0
    assert faithfulness("Hotel stays are not capped at $220 per night in most cities.", CTX)[0] == 0.0
    assert faithfulness("Hotel stays are capped at $220 per night. Employees also get free parking.", CTX)[0] == 0.5
    assert faithfulness(ABSTAIN_TEXT, CTX)[0] is None


def test_answer_metrics_penalise_outdated_facts():
    q = {"answerable": True, "facts": [["$220"]], "forbidden": [["$180"]]}
    assert answer_metrics(q, "The cap is $220.", False)["correct"] == 1.0
    assert answer_metrics(q, "The cap is $220, or $180 in the old policy.", False)["correct"] == 0.0
    assert answer_metrics({"answerable": False}, ABSTAIN_TEXT, True)["correct"] == 1.0


# ---------------------------------------------------------------- LLM generator (fake transport, no network)
@pytest.mark.parametrize("provider,reply", [
    ("gemini", {"candidates": [{"content": {"parts": [{"text": "It is 24 days. [1]"}]}}]}),
    ("openai", {"choices": [{"message": {"content": "It is 24 days. [1]"}}]}),
    ("anthropic", {"content": [{"text": "It is 24 days. [1]"}]}),
])
def test_llm_generator_parses_each_provider(docs, tmp_path, monkeypatch, provider, reply):
    for var in ("GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(var, "test-key")
    calls = []
    gen = LLMGenerator(provider, transport=lambda url, headers, payload: calls.append(url) or reply, cache_dir=tmp_path)
    rag = RAG(cfg=Config(), docs=docs)
    hits = rag.retrieve("annual leave")
    first = gen.generate("annual leave?", hits)
    second = gen.generate("annual leave?", hits)  # served from the on-disk cache
    assert first.text == "It is 24 days. [1]" and first.citations == [hits[0].chunk.chunk_id]
    assert second.text == first.text and len(calls) == 1


def test_llm_abstention_and_missing_key(docs, tmp_path, monkeypatch):
    gen = LLMGenerator("openai", transport=lambda *a: {"choices": [{"message": {"content": "I could not find this in the documents."}}]}, cache_dir=tmp_path)
    assert gen.generate("x?", RAG(cfg=Config(), docs=docs).retrieve("x")).abstained
    assert is_abstention("I could not find this in the documents.")
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "LLM_PROVIDER"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(RuntimeError):
        LLMGenerator()


# ---------------------------------------------------------------- web app
def test_web_api_roundtrip():
    server = serve(port=0)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/ask", data=json.dumps({"question": "How long do OAuth access tokens last?"}).encode())
        body = json.load(urllib.request.urlopen(req))
        assert "1 hour" in body["answer"] and body["faithfulness"] == 1.0 and body["sources"]
        assert urllib.request.urlopen(f"http://127.0.0.1:{port}/").status == 200
        bad = urllib.request.Request(f"http://127.0.0.1:{port}/api/ask", data=b'{"question": ""}')
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(bad)
        assert err.value.code == 400
    finally:
        server.shutdown()
