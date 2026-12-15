"""Inspect the framing of a REA export without displaying its contents."""
import json

from src.rea_receipt import MAX_BYTES, inspect_export


def example(name):
    rows = [{"record": 1}, {"record": 2}]
    if name != "Interrupted":
        partial = name == "Filtered page"
        rows.append({"$rea": "jsonl/v1", "type": "metadata",
                     "records": {"path": ["normalized_result", "rows"],
                                 "emitted": 2, "source": 10 if partial else 2},
                     "context": {"normalized_result": {"coverage": {
                         "examined": 10 if partial else 2, "total": 100 if partial else 2,
                         "exhausted": not partial}}}})
    return "\n".join(json.dumps(row) for row in rows).encode()


def render_rea():
    import streamlit as st

    st.subheader("REA evidence check")
    st.caption("Check a jsonl/v1 object collection before using it in an analyst review.")
    name = st.radio("Export", ["Matching counts", "Filtered page", "Interrupted", "Upload JSONL"],
                    horizontal=True)
    if name == "Upload JSONL":
        st.caption("The Streamlit server processes the upload. Use a private instance for sensitive material.")
        upload = st.file_uploader("REA object collection (up to 2 MiB)", type=["jsonl"])
        if upload is None:
            return
        status = st.selectbox("Original REA command", ["Unknown", "Succeeded", "Failed"])
        code = {"Unknown": None, "Succeeded": 0, "Failed": 1}[status]
        raw = upload.getvalue() if upload.size <= MAX_BYTES else upload.getbuffer()[:MAX_BYTES + 1]
    else:
        raw = example(name)
        code = None if name == "Interrupted" else 0
        st.caption("Synthetic example. No external calls.")
    result = inspect_export(raw, code)
    show = {"framed": st.success, "review": st.warning, "blocked": st.error}
    show[result["status"]](result["reason"])
    for column, field in zip(st.columns(3), ["rows", "emitted", "source"]):
        column.metric({"rows": "Rows read", "emitted": "Reported output", "source": "Source rows"}[field],
                      result.get(field, "Unknown"))
    st.caption("Matching counts establish framing only. Review the original source and its limitations.")
    if result["status"] != "blocked":
        result["decision"] = st.selectbox("Analyst disposition",
            ["Pending", "Request more evidence", "Escalate", "Retain for manual review"],
            key=f"disposition_{result['sha256']}_{code}")
    result["example"] = name
    st.download_button("Download check receipt", json.dumps(result, indent=2),
                       file_name="rea_check.json", mime="application/json")
