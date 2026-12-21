"""Local checks for two analyst-coded observations of the same claim."""
from datetime import date


def evaluate_evidence(source, excerpt, published_date, max_age=90, *, as_of=None):
    if type(max_age) is not int or max_age < 0:
        raise ValueError("Enter a nonnegative whole number of days.")
    issues = []
    for field, value in (("source", source), ("excerpt", excerpt)):
        if not isinstance(value, str) or not value.strip():
            issues.append(f"Missing {field}")
    age = None
    try:
        age = ((as_of or date.today()) - date.fromisoformat(published_date)).days
    except (ValueError, TypeError):
        issues.append("Invalid publication date")
    else:
        if age < 0:
            issues.append("Future publication date")
        elif age > max_age:
            issues.append("Outside freshness window")
    return dict(source=source, age_days=age, issues=issues,
                status="NEEDS_REVIEW" if issues else "CHECKS_PASSED",
                human_review_required=bool(issues))


def compare(rows, as_of, max_age):
    if len(rows) != 2:
        raise ValueError("Two observations required")
    checks = [evaluate_evidence(r["source"], r["excerpt"], r["published"], max_age,
                                as_of=as_of) for r in rows]
    reasons = [issue for check in checks for issue in check["issues"]]
    if any(not r["scope"].strip() for r in rows) or len({r["scope"].strip().casefold() for r in rows}) != 1:
        reasons.append("Confirm the same claim, population and observation period")
    if len({r["source"].strip().casefold() for r in rows}) < 2:
        reasons.append("Duplicate source name")
    positions = {r["position"] for r in rows}
    if not positions <= {"Affirms", "Denies"}:
        reasons.append("Unclear position")
    if reasons:
        status = "NEEDS_REVIEW"
    elif len(positions) == 2:
        status = "POTENTIAL_CONFLICT"
        reasons.append("Opposing analyst labels in matching scope")
    else:
        status = "LABELS_AGREE"
    return dict(status=status, reasons=reasons, checks=checks, as_of=as_of.isoformat(),
                max_age_days=max_age, observations=rows)


def render():
    import json
    import streamlit as st

    st.subheader("Evidence reliability")
    st.caption("Compare analyst labels for one claim. Use non-sensitive examples. "
               "The app does not infer meaning or verify source authenticity.")
    today = st.date_input("Review date", date.today())
    if today is None:
        st.info("Choose a review date.")
        return
    days = st.slider("Maximum publication age in days", 0, 365, 90)
    rows = []
    for i, column in enumerate(st.columns(2)):
        with column:
            st.write(f"Observation {i+1}")
            rows.append(dict(
                source=st.text_input("Source", f"Demo report {i+1}", key=f"source_{i}"),
                scope=st.text_input("Claim and scope", "All Q1 backup checks passed for team A", key=f"scope_{i}"),
                published=st.text_input("Published (YYYY-MM-DD)", date.today().isoformat(), key=f"pub_{i}"),
                excerpt=st.text_area("Excerpt", ["All checks passed.", "One check failed."][i], key=f"text_{i}"),
                position=st.selectbox("Analyst label", ["Affirms", "Denies", "Unclear"], index=i, key=f"pos_{i}")))
    report = compare(rows, today, days)
    st.write(report["status"])
    st.dataframe(report["checks"], hide_index=True)
    for reason in report["reasons"]:
        st.warning(reason)
    st.caption("Check the original reports before relying on either claim. Download includes entered text.")
    st.download_button("Download comparison", json.dumps(report, indent=2), "comparison.json", "application/json")
