"""Offline multinomial Naive Bayes for the completed-review exercise."""
import re
from collections import Counter
from math import fsum, log

# Separate synthetic training sentences. Both classes have equal prior weight.
OUTCOMES = (
    "The review found two missing entries.",
    "Inspectors confirmed the inventory was accurate.",
    "The audit identified three unresolved discrepancies.",
    "The team checked the register and verified every entry.",
    "All reviewed records matched the register.",
    "The review closed with no discrepancies.",
    "The completed check revealed an outdated entry.",
    "An audit of invoices found one duplicate.",
)
OTHER = (
    "The team requested access for an upcoming inspection.",
    "The review was scheduled for next month.",
    "The index lists the review participants.",
    "The team has not completed the check.",
    "The audit is pending and findings are unavailable.",
    "The bulletin includes a link to the register.",
    "Inspectors plan to check for missing entries.",
    "The meeting was confirmed for Monday.",
)


def tokens(text):
    return re.findall(r"[a-z]+", text.lower())


def train_weights(outcomes, other):
    positive = Counter(tokens(" ".join(outcomes)))
    negative = Counter(tokens(" ".join(other)))
    vocabulary = positive.keys() | negative.keys()
    positive_total = positive.total() + len(vocabulary)
    negative_total = negative.total() + len(vocabulary)
    return {
        word: log((positive[word] + 1) / positive_total)
              - log((negative[word] + 1) / negative_total)
        for word in vocabulary
    }


def score_reviews(excerpts):
    weights = train_weights(OUTCOMES, OTHER)
    return {number: fsum(weights.get(word, 0.0) for word in tokens(text))
            for number, text in enumerate(excerpts, 1)}
