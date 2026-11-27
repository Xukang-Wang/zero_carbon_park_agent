"""Lightweight hybrid BM25 + keyword RAG retrieval over curated domain knowledge cards."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

CARDS_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge_cards.json"
_CACHE = None


def _tokenize(text: str) -> list[str]:
    """Mixed Chinese character-bigram + alphanumeric word tokenizer (zero external deps)."""
    text = text.lower()
    words = re.findall(r"[a-z0-9_./+-]+", text)
    cjk_runs = re.findall(r"[\u4e00-\u9fff]+", text)
    cjk_tokens = []
    for run in cjk_runs:
        if len(run) == 1:
            cjk_tokens.append(run)
        else:
            for i in range(len(run) - 1):
                cjk_tokens.append(run[i : i + 2])
    return words + cjk_tokens


def load_cards() -> list[dict]:
    global _CACHE
    if _CACHE is None:
        _CACHE = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    return _CACHE


def retrieve(query: str, top_k: int = 3) -> list[dict]:
    """Retrieve top-K domain knowledge cards via BM25 + exact tag boost."""
    cards = load_cards()
    q_tokens = _tokenize(query)
    if not q_tokens:
        return [{"score": 1.0, **c} for c in cards[:top_k]]

    docs = []
    df: dict[str, int] = {}
    for c in cards:
        blob = f"{c['title']} {' '.join(c['tags'])} {c['category']} {c['summary']}"
        toks = _tokenize(blob)
        docs.append(toks)
        for t in set(toks):
            df[t] = df.get(t, 0) + 1

    n_docs = len(cards)
    avgdl = sum(len(d) for d in docs) / max(1, n_docs)
    k1, b = 1.5, 0.75
    q_lower = query.lower()

    scored = []
    for card, doc_toks in zip(cards, docs):
        tf: dict[str, int] = {}
        for t in doc_toks:
            tf[t] = tf.get(t, 0) + 1
        dl = len(doc_toks) or 1
        score = 0.0
        for qt in set(q_tokens):
            if qt not in tf:
                continue
            idf = math.log(1.0 + (n_docs - df.get(qt, 0) + 0.5) / (df.get(qt, 0) + 0.5))
            num = tf[qt] * (k1 + 1.0)
            den = tf[qt] + k1 * (1.0 - b + b * dl / avgdl)
            score += idf * (num / den)
        # Exact tag hit boost for high domain precision
        for tag in card["tags"]:
            if tag.lower() in q_lower:
                score += 3.2
        scored.append((score, card))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    max_s = scored[0][0] if scored and scored[0][0] > 0 else 1.0
    results = []
    for s, c in scored[:top_k]:
        norm = round(min(0.99, s / max_s) if s > 0 else 0.15, 2)
        results.append({**c, "relevance": norm})
    return results
