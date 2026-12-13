"""Offline reviewer exercise with synthetic sources and fixed relevance labels."""
import json

from src.evidence_briefing import rank_evidence

# Relevant excerpts describe a completed review and give its outcome.
EXCERPTS = [
    "A review was scheduled for Friday.",
    "The lab completed its review and found two missing inventory records.",
    "The monthly bulletin lists the identifier in its index.",
    "A second team completed its review and confirmed all records were current.",
    "The review owner requested access to the inventory.",
    "The final audit matched all six records to the inventory.",
]
RELEVANT = {2, 4, 6}
BASELINE = [1, 2, 3]
EXAMPLES = {"Improved selection": [4, 2, 6], "Regression": [1, 3, 5], "Abstention": []}


def score(ids):
    """Empty positions count as misses. Rank 1 is the first result."""
    hits = [rank for rank, number in enumerate(ids[:3], 1) if number in RELEVANT]
    return {"precision_at_3": len(hits) / 3, "first_relevant_rank": hits[0] if hits else None}


def evaluate(ids):
    report = {
        "status": "completed",
        "cve_id": "CVE-2099-1234",
        "sources": [{"excerpt": text} for text in EXCERPTS],
    }
    # Replay a reviewer selection through the same validator as the live adapter.
    result = rank_evidence(report, lambda _: json.dumps({"selected_ids": ids}))
    positions = [item["lookup_position"] for item in result["selected_sources"]]
    return {
        "scope": "Synthetic reviewer exercise with zero network calls",
        "status": result["status"],
        "original_order": score(BASELINE),
        "selected_ids": positions,
        "selection": score(positions),
    }


def render_benchmark():
    import streamlit as st

    with st.expander("Evidence ranking lab"):
        st.caption("Synthetic reports · Offline exercise · No model calls")
        st.write("Which excerpts describe a completed review and give its outcome?")
        for number, excerpt in enumerate(EXCERPTS, 1):
            st.text(f"{number}. {excerpt}")
        ids = st.multiselect("Choose up to three IDs in reading order", options=list(range(1, 7)),
                             max_selections=3, key="briefing_lab_ids")
        if st.button("Score my selection"):
            result = evaluate(ids)
            if result["status"] == "abstained":
                st.info("You abstained. All three slots count as misses in this exercise.")
            for label, key in [("Original order (1, 2, 3)", "original_order"),
                               ("Your selection", "selection")]:
                metrics = result[key]
                rank = metrics["first_relevant_rank"] or "none"
                st.write(f"{label} · Precision@3 {metrics['precision_at_3']:.1%} · First relevant rank {rank}")
            st.caption("IDs 2, 4 and 6 contain outcomes. The other excerpts describe plans, an index or a request.")
            st.download_button("Download exercise results", json.dumps(result, indent=2),
                               file_name="ranking_exercise.json", mime="application/json",
                               on_click="ignore")


if __name__ == "__main__":
    for name, ids in EXAMPLES.items():
        print(name, json.dumps(evaluate(ids), indent=2))
