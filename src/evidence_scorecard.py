"""Streamlit display for the versioned offline evidence-quality suite."""

import hashlib
import json

from eval.evaluate_evidence_quality import REFERENCE, SCOPE, evaluate


def render_scorecard(root, graph_sha256):
    import streamlit as st

    with st.expander("Evidence Quality Scorecard"):
        st.caption(SCOPE)
        try:
            raw_reference = (root / REFERENCE).read_bytes()
        except OSError:
            st.warning("Evidence quality reference cases are unavailable.")
            return
        key = (graph_sha256, hashlib.sha256(raw_reference).hexdigest())
        if st.button("Run evidence quality checks", key="run_evidence_quality"):
            st.session_state.pop("evidence_quality", None)
            try:
                report = evaluate(raw_reference, root=root)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                st.error("The evidence quality checks could not complete.")
                return
            st.session_state["evidence_quality"] = (key, report)
        run = st.session_state.get("evidence_quality")
        if run is None or run[0] != key:
            return
        report = run[1]
        rows = report["cases"]
        st.metric("Evidence quality cases passed", f"{report['passed']}/{len(rows)}")
        st.dataframe([
            {"Case": row["id"], "Expected": row["expected_status"], "Actual": row["actual_status"],
             "Tool calls": row["tool_calls"], "Provider calls": row["provider_calls"],
             "Result": ", ".join(row["failed_checks"]) or "Pass"}
            for row in rows
        ], hide_index=True)
        for row in rows:
            st.text(row["question"])
            st.caption(row["review_note"])
            for source in row["sources"]:
                st.code(source["source_file"] + ":" + source["source_location"], language=None)
                st.text(source["excerpt"])
        st.download_button(
            "Download evidence quality results", json.dumps(report, indent=2),
            file_name="evidence-quality-results.json", mime="application/json",
        )
