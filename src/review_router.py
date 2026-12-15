"""Route literal and outcome searches over a bounded set of review excerpts."""
import re

from eval.review_ranker import score_reviews
from src.evidence_briefing import MAX_CANDIDATES, MAX_SELECTIONS, rank_evidence

MIN_SCORE = 0.5


def route_review(excerpts, *, keyword=None, call_budget=0, generate=None):
    """The caller supplies the task and an explicit per-request provider budget."""
    if type(call_budget) is not int or call_budget not in (0, 1):
        raise ValueError("Choose zero or one provider call.")
    if len(excerpts) > MAX_CANDIDATES or any(
        not isinstance(text, str) or not text.strip() for text in excerpts
    ):
        raise ValueError("Provide up to eight nonempty text excerpts.")
    receipt = {"route": "abstain", "selected_ids": [], "provider_attempts": 0,
               "call_budget": call_budget, "human_review_required": True}
    if not excerpts:
        return {**receipt, "reason": "No evidence supplied."}

    if keyword is not None:
        term = " ".join(keyword.casefold().split())
        if not term:
            raise ValueError("Enter a word or phrase.")
        pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
        matches = [i for i, text in enumerate(excerpts, 1)
                   if pattern.search(" ".join(text.casefold().split()))]
        return {**receipt, "route": "keyword", "selected_ids": matches,
                "reason": "Literal lookup returns matching source IDs in input order."}

    scores = score_reviews(excerpts)
    order = sorted(scores, key=scores.get, reverse=True)
    top = order[:MAX_SELECTIONS]
    receipt.update(scores=scores, threshold=MIN_SCORE)
    if scores[top[0]] <= 0:
        return {**receipt, "reason": "No positive local evidence score."}

    tied = len(order) > MAX_SELECTIONS and scores[top[-1]] == scores[order[MAX_SELECTIONS]]
    if scores[top[-1]] >= MIN_SCORE and not tied:
        return {**receipt, "route": "naive_bayes", "selected_ids": top,
                "reason": "All shortlisted scores meet the threshold with no cutoff tie."}

    reason = "Tie at the cutoff." if tied else "Weak evidence at the cutoff."
    if call_budget and generate is not None:
        report = {"status": "completed", "cve_id": None,
                  "sources": [{"excerpt": text} for text in excerpts]}
        result = rank_evidence(report, lambda data: generate(data["candidates"]))
        receipt.update(provider_attempts=result["provider_attempts"], provider_status=result["status"])
        if result["status"] == "ready":
            return {**receipt, "route": "llm", "reason": reason,
                    "selected_ids": [source["lookup_position"] for source in result["selected_sources"]]}
        if result["status"] == "abstained":
            return {**receipt, "reason": reason + " The model abstained."}
        reason += " Ranking unavailable. Showing local matches only."
    else:
        reason += " External ranking disabled."
    cutoff = scores[top[-1]] if tied else 0
    selected = [i for i in top if scores[i] >= MIN_SCORE and scores[i] > cutoff]
    return {**receipt, "route": "local_review" if selected else "abstain",
            "reason": reason, "selected_ids": selected}
