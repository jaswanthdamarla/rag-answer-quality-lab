"""Small, dependency-free text utilities shared by retrieval, generation and metrics."""
from __future__ import annotations

import re

STOPWORDS = frozenset(
    """
    a an the and or but if then than so of to in on at by for with from as into about over under
    is are was were be been being am do does did done has have had having
    it its this that these those there here
    i me my we our you your they their them he she his her
    what which who whom whose when where why how
    can could should would will shall may might must
    many much any some each every per
    also just very more most such only own same too
    tell us please
    """.split()
)

NEGATIONS = frozenset({"not", "no", "never", "cannot", "without", "neither", "nor", "except", "unless"})

_COMMA_IN_NUMBER = re.compile(r"(?<=\d),(?=\d{3}\b)")
_TOKEN = re.compile(r"[a-z]+|\d+(?:[.:]\d+)*")
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9$`(])")
_CITATION = re.compile(r"\[[^\[\]]{1,60}\]")


def normalize(text: str) -> str:
    """Lowercase, drop thousands separators ("6,000" -> "6000") and collapse whitespace."""
    text = _COMMA_IN_NUMBER.sub("", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(normalize(text))


def stem(word: str) -> str:
    """A deliberately crude suffix stripper (rules/rule, retries/retry, approved/approve all collapse)."""
    if len(word) <= 3 or not word.isalpha():
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("ing") and len(word) > 5:
        word = word[:-3]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
    elif word.endswith("es") and word[:-2].endswith(("s", "x", "z", "ch", "sh")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def content_terms(text: str) -> list[str]:
    """Stemmed, stop-word-free terms. Numbers are kept verbatim because they carry the facts."""
    return [stem(t) for t in tokens(text) if t not in STOPWORDS]


def numbers(text: str) -> set[str]:
    return {t for t in tokens(text) if t[0].isdigit()}


def has_negation(text: str) -> bool:
    low = normalize(text).replace("n't", " not")
    return any(t in NEGATIONS for t in re.findall(r"[a-z]+", low))


def strip_citations(text: str) -> str:
    return _CITATION.sub("", text).strip()


def split_claims(answer: str) -> list[str]:
    """Split an answer into checkable claims: sentence boundaries, and citation markers like [2] or [doc#1] also end a claim."""
    return split_sentences(_CITATION.sub("\n", answer))


def split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for block in re.split(r"\n+", text):
        block = block.strip()
        if not block:
            continue
        out.extend(s.strip() for s in _SENTENCE_BOUNDARY.split(block) if s.strip())
    return out


def contains_phrase(text: str, phrase: str) -> bool:
    """Whole-token phrase match: '5%' does not match '95%', '$60' does not match '$600'."""
    pattern = r"(?<![\w.$%])" + re.escape(normalize(phrase)) + r"(?![\w%])"
    if phrase.strip().startswith("$"):
        pattern = r"(?<![\w.%])" + re.escape(normalize(phrase)) + r"(?![\w%])"
    return re.search(pattern, normalize(text)) is not None
