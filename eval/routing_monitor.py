"""Session-only monitoring for the synthetic review router."""
import json
from collections import Counter
from datetime import datetime, timezone
from statistics import mean, median
from uuid import uuid4

from eval.review_benchmark import CASES
from eval.ranking_metrics import metrics

LIMIT = 100


def record(history, result, elapsed_ms):
    event = {key: result[key] for key in ("case", "task", "route", "provider_attempts")}
    event.update(id=uuid4().hex, time=datetime.now(timezone.utc).isoformat(),
                 elapsed_ms=elapsed_ms, original_ids=list(result["selected_ids"]),
                 provider_status=result.get("provider_status", "skipped"), review=None)
    return [*history, event][-LIMIT:]


def review_impact(event):
    """Compare the two shortlists only after an outcome review is saved."""
    review = event["review"]
    if (event["task"] != "Find completed reviews" or not review
            or review["decision"] not in {"Accept", "Correct"}):
        return None
    labels = CASES[event["case"]][1]
    before, after = event["original_ids"][:3], review["ids"][:3]
    gained = sorted(labels.intersection(after).difference(before))
    lost = sorted(labels.intersection(before).difference(after))
    delta = len(gained) - len(lost)
    return {
        "relevant_added": gained, "relevant_removed": lost,
        "precision_change": delta / 3,
        "coverage": "higher" if delta > 0 else "lower" if delta < 0 else "unchanged",
        "rr_before": metrics(before, 3, labels)["reciprocal_rank"],
        "rr_after": metrics(after, 3, labels)["reciprocal_rank"],
    }


def summarize(events):
    eligible = [event for event in events if event["task"] == "Find completed reviews"]
    reviews = [event for event in eligible if event["review"]]
    attempts = sum(event["provider_attempts"] for event in events)
    failures = sum(event["provider_status"] in {"invalid_response", "provider_unavailable"}
                   for event in events)
    scored = [impact for event in reviews if (impact := review_impact(event)) is not None]
    improvements = [item["precision_change"] for item in scored]
    routes = Counter(event["route"] for event in events)
    return {
        "runs": len(events), "routes": dict(routes), "provider_attempts": attempts,
        "provider_failures": failures, "failure_rate": failures / attempts if attempts else None,
        "abstention_rate": routes["abstain"] / len(events) if events else None,
        "median_ms": median(event["elapsed_ms"] for event in events) if events else None,
        "reviewed": len(reviews), "eligible": len(eligible),
        "decisions": dict(Counter(event["review"]["decision"] for event in reviews)),
        "scored_reviews": len(improvements),
        "coverage_changes": dict(Counter(item["coverage"] for item in scored)),
        "mrr_at_3_before": mean(item["rr_before"] for item in scored) if scored else None,
        "mrr_at_3_after": mean(item["rr_after"] for item in scored) if scored else None,
        "precision_at_3_change": mean(improvements) if improvements else None,
    }


def render_monitor():
    import streamlit as st

    st.subheader("Routing monitor")
    st.caption("Last 100 synthetic routing runs in this session. Download before closing or reloading.")
    events = st.session_state.get("route_history", [])
    if not events:
        st.info("Choose Review routing and click Run routing to record a decision.")
        return

    stats = summarize(events)
    columns = st.columns(4)
    columns[0].metric("Runs", stats["runs"])
    columns[1].metric("Median latency", f"{stats['median_ms']:.3f} ms")
    columns[2].metric("Abstention rate", f"{stats['abstention_rate']:.1%}")
    columns[3].metric("Outcomes reviewed", f"{stats['reviewed']} / {stats['eligible']}")
    st.bar_chart({"Route": list(stats["routes"]), "Runs": list(stats["routes"].values())},
                 x="Route", y="Runs", height=195)
    st.write(f"Provider failures or invalid responses: {stats['provider_failures']} "
             f"across {stats['provider_attempts']} attempts.")
    price = st.number_input("Assumed USD per provider attempt", min_value=0.0, value=0.0,
                            step=0.001, format="%.5f")
    skipped = stats["runs"] - stats["provider_attempts"]
    st.caption(f"{skipped} calls avoided versus one call per run. "
               f"Estimated API savings at this flat rate: ${skipped * price:.5f}. "
               "Actual token charges and local compute costs are excluded.")
    st.write("Review decisions", stats["decisions"])
    if stats["scored_reviews"]:
        st.metric("Reviewer change in Precision@3",
                  f"{100 * stats['precision_at_3_change']:+.1f} percentage points")
        st.caption(f"Average across {stats['scored_reviews']} accepted or corrected outcome reviews. "
                   "Each empty slot counts as a miss. Phrase searches and escalations are excluded.")

        changes = stats["coverage_changes"]
        st.write(f"Relevant excerpts per shortlist · more {changes.get('higher', 0)} · "
                 f"same {changes.get('unchanged', 0)} · fewer {changes.get('lower', 0)}")
        st.write(f"Mean reciprocal rank at 3 · {stats['mrr_at_3_before']:.3f} before → "
                 f"{stats['mrr_at_3_after']:.3f} after")
        st.caption("The first relevant excerpt scores 1 in first place, ½ in second, "
                   "⅓ in third and 0 when absent. Only scored reviews contribute.")

    st.subheader("Review a decision")
    choices = {event["id"]: event for event in reversed(events)}

    def label(key):
        event = choices[key]
        status = event["review"]["decision"] if event["review"] else "Pending"
        if event["task"] == "Find a phrase":
            status = "Lookup only"
        return f"{event['time'][11:19]} UTC · {event['case']} · {event['route']} · {status} · {key[:6]}"

    key = st.selectbox("Run", list(choices), format_func=label)
    event = choices[key]
    st.write(event["task"], "— original IDs", event["original_ids"])
    st.caption(f"Provider status: {event['provider_status']} · Elapsed: {event['elapsed_ms']:.3f} ms")
    for number, excerpt in enumerate(CASES[event["case"]][0], 1):
        st.text(f"{number}. {excerpt}")
    if event["review"]:
        st.json(event["review"])
        impact = review_impact(event)
        if impact is not None:
            st.subheader("What changed in this shortlist?")
            st.write("Relevant IDs added", impact["relevant_added"] or "None")
            st.write("Relevant IDs removed", impact["relevant_removed"] or "None")
            st.write(f"First relevant result · reciprocal rank {impact['rr_before']:.3f} → "
                     f"{impact['rr_after']:.3f}")
            st.caption("Relevance uses synthetic reference labels. It does not verify factual claims.")
    elif event["task"] == "Find a phrase":
        st.info("Search text is omitted from monitoring. Review outcome searches here.")
    else:
        decision = st.radio("Reviewer decision", ["Accept", "Correct", "Escalate"],
                            key=f"decision_{key}", horizontal=True)
        ids = event["original_ids"]
        if decision == "Correct":
            ids = st.multiselect("Revised IDs in priority order", list(range(1, 7)),
                                 default=ids, max_selections=3, key=f"ids_{key}")
        reason = st.selectbox("Reason", ["Supported by evidence"] if decision == "Accept" else
                              ["Missing evidence", "Irrelevant result", "Ambiguous wording", "Other"],
                              key=f"reason_{key}")
        if st.button("Save review", disabled=decision == "Correct" and ids == event["original_ids"]):
            event["review"] = {"decision": decision, "reason": reason,
                               "ids": None if decision == "Escalate" else ids,
                               "time": datetime.now(timezone.utc).isoformat()}
            st.rerun()
    st.download_button("Download session report", json.dumps({
        "summary": stats, "assumed_usd_per_attempt": price,
        "estimated_savings_usd": skipped * price,
        "events": [dict(item, impact=review_impact(item)) for item in events],
    }, indent=2), file_name="routing_session.json", mime="application/json")
