"""Lightweight extractive summarizer + simple explainer (no model download needed).
Swap summarize() for a PyTorch/transformers model when you want abstractive output."""
import re
from collections import Counter

STOP = set("the a an and or of to in is are was were be for on with as by at from that this it its".split())


def split_sentences(text: str):
    return [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n{2,}", text) if len(s.strip()) > 20]


def summarize(text: str, max_sentences: int = 5) -> str:
    sents = split_sentences(text)
    if len(sents) <= max_sentences:
        return " ".join(sents) or text[:500]
    freq = Counter(w for w in re.findall(r"\w+", text.lower()) if w not in STOP)
    scored = [(sum(freq[w] for w in re.findall(r"\w+", s.lower())) / (len(s.split()) + 1), i, s)
              for i, s in enumerate(sents)]
    top = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
    return " ".join(s for _, _, s in top)


def explain(text: str, max_terms: int = 8):
    """Returns key terms (most frequent long words) to help the user study difficult text."""
    words = [w for w in re.findall(r"[A-Za-z]{6,}", text.lower()) if w not in STOP]
    return [w for w, _ in Counter(words).most_common(max_terms)]
