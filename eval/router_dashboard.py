"""Interactive routing exercise with fixed synthetic inputs."""
import json
import os
from time import perf_counter

from eval.routing_monitor import record

from eval.review_benchmark import CASES, live_generator
from src.review_router import route_review


def generate_review(candidates):
    # This workspace tracks attempts only. Token prices belong to the CLI benchmark.
    generate = live_generator(os.environ["ANTHROPIC_MODEL"])
    return generate(candidates, {})


def render_router():
    import streamlit as st

    st.subheader("Review routing")
    st.caption("Synthetic excerpts · Human review required")
    case = st.selectbox("Review case", list(CASES))
    texts, _ = CASES[case]
    task = st.radio("Task", ["Find completed reviews", "Find a phrase"], horizontal=True)
    keyword = None
    budget = 0
    if task == "Find a phrase":
        keyword = st.text_input("Word or phrase", "confirmed", max_chars=100)
        if not keyword.strip():
            st.info("Enter a search phrase.")
            return
    elif (os.getenv("THREAT_ENABLE_REVIEW_ROUTER", "").lower() == "true"
          and os.getenv("ANTHROPIC_MODEL") and os.getenv("ANTHROPIC_API_KEY")):
        budget = int(st.checkbox("Allow one paid Anthropic request if the local cutoff is uncertain"))
    else:
        st.caption("External ranking is disabled. Try Backup review to see a partial shortlist.")

    key = (case, keyword, budget, os.getenv("ANTHROPIC_MODEL"))
    if st.button("Run routing", type="primary"):
        start = perf_counter()
        result = route_review(texts, keyword=keyword, call_budget=budget, generate=generate_review)
        elapsed_ms = (perf_counter() - start) * 1000
        result.update(case=case, task=task, keyword=keyword)
        st.session_state["route_history"] = record(
            st.session_state.get("route_history", []), result, elapsed_ms)
        st.session_state["routing_result"] = (key, result)
    stored = st.session_state.get("routing_result")
    if not stored or stored[0] != key:
        return
    result = stored[1]
    st.write(f"Route **{result['route']}** · Provider attempts **{result['provider_attempts']}**")
    st.info(result["reason"])
    if keyword is None:
        st.caption("The local cutoff of 0.5 log odds is an experimental rule. It is not a probability.")
    if not result["selected_ids"]:
        st.write("No excerpts selected.")
    for i in result["selected_ids"]:
        st.text(f"{i}. {texts[i - 1]}")
    with st.expander("Inspect all candidates and routing decision"):
        for i, text in enumerate(texts, 1):
            st.text(f"{i}. {text}")
        st.json(result)
    st.download_button("Download routing decision", json.dumps(result, indent=2),
                       file_name="review_route.json", mime="application/json")
