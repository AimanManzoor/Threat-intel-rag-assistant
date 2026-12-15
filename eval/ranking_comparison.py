"""Measure sensitivity to input order on the six synthetic reviewer excerpts."""
import json
from itertools import permutations
from statistics import mean

from eval.review_ranker import score_reviews
from eval.ranking_metrics import OUTCOME_WORDS, keyword_scores, metrics
from eval.review_benchmark import benchmark
from eval.briefing_benchmark import EXCERPTS, RELEVANT

IDS = tuple(range(1, len(EXCERPTS) + 1))


CHALLENGE = [
    "The coordinator confirmed the audit date and completed the calendar invite.",
    "The completed inspection found no missing inventory tags.",
    "Reviewers have not resolved the question of when to begin.",
    "Reconciliation uncovered a duplicate invoice in the ledger.",
    "The review ended with every item accounted for.",
    "The team matched reviewers to assignments for next week.",
]
CASES = {
    "Original exercise": (EXCERPTS, RELEVANT),
    "Ambiguous wording": (CHALLENGE, {2, 4, 5}),
}


def compare(k, case="Original exercise"):
    excerpts, relevant = CASES[case]
    if not 1 <= k <= len(IDS):
        raise ValueError("Choose a review depth within the available reports.")
    scores = keyword_scores(excerpts)
    ml_scores = score_reviews(excerpts)
    original, ranked, learned = [], [], []
    for order in permutations(IDS):
        reordered = sorted(order, key=scores.get, reverse=True)
        original.append(metrics(order, k, relevant))
        ranked.append(metrics(reordered, k, relevant))
        learned.append(metrics(sorted(order, key=ml_scores.get, reverse=True), k, relevant))

    def averages(rows):
        return {key: mean(row[key] for row in rows) for key in rows[0]}

    return {"scope": "Synthetic order sensitivity only", "depth": k, "case": case,
            "orders": len(original), "original": averages(original),
            "keyword": averages(ranked), "naive_bayes": averages(learned),
            "ml_log_odds": ml_scores, "keywords": sorted(OUTCOME_WORDS),
            "relevant_ids": sorted(relevant), "excerpts": excerpts}


def render_comparison():
    import streamlit as st

    st.subheader("How much does report order matter?")
    st.caption("Six synthetic evaluation excerpts · 720 possible orders · No API calls")
    st.write("Find completed reviews that state an outcome. Choose how many excerpts an analyst can read.")
    k = st.slider("Reports reviewed", 1, len(IDS), 3)
    case = st.selectbox("Exercise", list(CASES))
    result = compare(k, case)
    excerpts, relevant = CASES[case]
    method = st.radio("Compare with input order", ["Keyword rule", "Naive Bayes"], horizontal=True)
    selected = "keyword" if method == "Keyword rule" else "naive_bayes"
    for column, (key, label) in zip(st.columns(3), [
        ("precision", f"Precision@{k}"), ("recall", f"Recall@{k}"),
        ("reciprocal_rank", f"MRR@{k}"),
    ]):
        baseline = result["original"][key]
        candidate = result[selected][key]
        column.metric(label, f"{candidate:.3f}", f"{candidate - baseline:+.3f}")
        column.caption(f"Original order average {baseline:.3f}")
    st.caption(f"Values show {method}. Deltas compare it with input order. Higher is better.")
    st.table([{"Method": label, f"Precision@{k}": round(result[name]["precision"], 3),
               f"Recall@{k}": round(result[name]["recall"], 3),
               f"MRR@{k}": round(result[name]["reciprocal_rank"], 3)}
              for name, label in [("original", "Input order"), ("keyword", "Keyword rule"),
                                  ("naive_bayes", "Naive Bayes")]])
    st.caption("Naive Bayes learns word weights from 16 separate synthetic sentences. "
               "Positive log odds favor a completed review with an outcome. "
               "A word-count model can miss negation and context.")
    st.write("Precision measures the share of reviewed reports that qualify. Recall measures the share "
             "of qualifying reports found. MRR averages the reciprocal position of the first hit, "
             "scoring zero when none appears within the review limit.")
    with st.expander("Test three new review cases"):
        st.caption("Fixed top three per case, independent of the slider. Synthetic examples with separate labels. "
                   "Elapsed time includes fitting Naive Bayes on each run. Local API cost is zero.")
        if st.button("Run offline benchmark"):
            st.session_state["review_benchmark"] = benchmark()
        rows = st.session_state.get("review_benchmark")
        if rows:
            st.table([{"Case": row["case"], "Method": row["method"],
                       "Precision@3": f"{row['precision']:.1%}",
                       "First hit reciprocal rank": round(row["reciprocal_rank"], 3),
                       "Elapsed ms": row["elapsed_ms"]} for row in rows])
            st.download_button("Download benchmark JSON", json.dumps(rows, indent=2),
                               file_name="review_benchmark.json", mime="application/json")
    st.markdown("#### Inspect one ordering")
    st.caption("The rule counts distinct matching words and preserves input order for ties. "
               "Keywords were chosen using the original exercise. The 720 orders reuse the same six excerpts.")
    scores = keyword_scores(excerpts)
    ml_scores = result["ml_log_odds"]
    keyword_order = sorted(IDS, key=scores.get, reverse=True)
    ml_order = sorted(IDS, key=ml_scores.get, reverse=True)
    ordered = keyword_order if selected == "keyword" else ml_order
    st.table([{"Original position": i, "Keyword rank": keyword_order.index(i) + 1,
               "ML rank": ml_order.index(i) + 1, "ML log odds": round(ml_scores[i], 3),
               "Excerpt": excerpts[i - 1],
               "Matches": scores[i], "Relevant": i in relevant}
              for i in ordered])
    st.caption("Keywords used — " + ", ".join(result["keywords"]))
    st.download_button("Download comparison", json.dumps(result, indent=2),
                       file_name="ranking_comparison.json", mime="application/json")


if __name__ == "__main__":
    print(json.dumps([compare(3, case) for case in CASES], indent=2))
