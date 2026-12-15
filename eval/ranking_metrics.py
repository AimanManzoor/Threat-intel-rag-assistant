import re

from eval.briefing_benchmark import RELEVANT

OUTCOME_WORDS = {"completed", "confirmed", "matched", "found", "resolved"}


def keyword_scores(excerpts):
    return {number: len(OUTCOME_WORDS.intersection(re.findall(r"[a-z]+", text.lower())))
            for number, text in enumerate(excerpts, 1)}


def metrics(order, k, relevant=RELEVANT):
    hits = [rank for rank, number in enumerate(order[:k], 1) if number in relevant]
    return {"precision": len(hits) / k, "recall": len(hits) / len(relevant),
            "reciprocal_rank": 1 / hits[0] if hits else 0}
