"""Measure sensitivity to input order on the six synthetic reviewer excerpts."""
import json
import re
from itertools import permutations
from statistics import mean

from eval.briefing_benchmark import EXCERPTS, RELEVANT

OUTCOME_WORDS = {"completed", "confirmed", "matched", "found", "resolved"}
IDS = tuple(range(1, len(EXCERPTS) + 1))


def keyword_scores(excerpts):
    return {number: len(OUTCOME_WORDS.intersection(re.findall(r"[a-z]+", text.lower())))
            for number, text in enumerate(excerpts, 1)}


def metrics(order, k):
    hits = [rank for rank, number in enumerate(order[:k], 1) if number in RELEVANT]
    return {"precision": len(hits) / k, "recall": len(hits) / len(RELEVANT),
            "reciprocal_rank": 1 / hits[0] if hits else 0}


def compare(k):
    if not 1 <= k <= len(IDS):
        raise ValueError("Choose a review depth within the available reports.")
    scores = keyword_scores(EXCERPTS)
    original, ranked = [], []
    for order in permutations(IDS):
        reordered = sorted(order, key=scores.get, reverse=True)
        original.append(metrics(order, k))
        ranked.append(metrics(reordered, k))

    def averages(rows):
        return {key: mean(row[key] for row in rows) for key in rows[0]}

    return {"scope": "Synthetic order sensitivity only", "depth": k,
            "orders": len(original), "original": averages(original),
            "keyword": averages(ranked), "keywords": sorted(OUTCOME_WORDS),
            "relevant_ids": sorted(RELEVANT), "excerpts": EXCERPTS}


def render_comparison():
    import streamlit as st

    st.subheader("How much does report order matter?")
    st.caption("Six synthetic excerpts · 720 possible orders · No API calls")
    st.write("Find completed reviews that state an outcome. Choose how many excerpts an analyst can read.")
    k = st.slider("Reports reviewed", 1, len(IDS), 3)
    result = compare(k)
    for column, (key, label) in zip(st.columns(3), [
        ("precision", f"Precision@{k}"), ("recall", f"Recall@{k}"),
        ("reciprocal_rank", f"MRR@{k}"),
    ]):
        baseline = result["original"][key]
        candidate = result["keyword"][key]
        column.metric(label, f"{candidate:.3f}", f"{candidate - baseline:+.3f}")
        column.caption(f"Original order average {baseline:.3f}")
    st.caption("Values show keyword ranking. Deltas compare it with input order. Higher is better.")
    st.write("Precision measures the share of reviewed reports that qualify. Recall measures the share "
             "of qualifying reports found. MRR averages the reciprocal position of the first hit, "
             "scoring zero when none appears within the review limit.")
    st.markdown("#### Inspect one ordering")
    st.caption("The rule counts distinct matching words and preserves input order for ties. "
               "Keywords were chosen using this exercise. The 720 orders reuse the same six excerpts.")
    scores = keyword_scores(EXCERPTS)
    ordered = sorted(IDS, key=scores.get, reverse=True)
    st.table([{"Original position": i, "Keyword rank": rank, "Excerpt": EXCERPTS[i - 1],
               "Matches": scores[i], "Relevant": i in RELEVANT}
              for rank, i in enumerate(ordered, 1)])
    st.caption("Keywords used — " + ", ".join(result["keywords"]))
    st.download_button("Download comparison", json.dumps(result, indent=2),
                       file_name="ranking_comparison.json", mime="application/json")


if __name__ == "__main__":
    print(json.dumps(compare(3), indent=2))
