"""A transparent lexical baseline for checking answers against reference text."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass


STOP_WORDS = set("""
a about above after again against all am an and any are as at be because been before
being below between both but by can could did do does doing down during each few for
from further had has have having he her here hers herself him himself his how i if in
into is it its itself me more most my myself no nor of off on once only or other our
ours ourselves out over own same she should so some such than that the their theirs
them themselves then there these they this those through to too under until up very
was we were what when where which while who whom why will with would you your
""".split())
NEGATION_RE = re.compile(
    r"\b(?:no|not|never|without|cannot|can't|won't|wouldn't|shouldn't|couldn't|"
    r"don't|doesn't|didn't|isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't|"
    r"mustn't|shan't|n't)\b",
    re.I,
)
TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’][a-z]+)?", re.I)
SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+|\s*;\s*")


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: str
    evidence: list[str]
    coverage: float
    explanation: str

    def to_dict(self) -> dict:
        return asdict(self)


def split_claims(text: str) -> list[str]:
    """Split on sentence punctuation, newlines, and semicolons."""
    return [part.strip() for part in SPLIT_RE.split(text.strip()) if part.strip()]


def _terms(text: str) -> set[str]:
    return {
        match.group(0).lower().replace("’", "'")
        for match in TOKEN_RE.finditer(text)
        if match.group(0).lower() not in STOP_WORDS and len(match.group(0)) > 1
    }


def _overlap(terms: set[str], sentence_terms: set[str]) -> float:
    return len(terms & sentence_terms) / len(terms) if terms else 0.0


def _is_negated(text: str) -> bool:
    return bool(NEGATION_RE.search(text))


def check_answer(reference: str, answer: str) -> list[ClaimResult]:
    """Assign each answer claim a verdict and its closest reference sentence.

    Coverage is the share of distinct, non-stopword claim terms present in one
    reference sentence. The thresholds are intentionally visible and documented.
    """
    reference_sentences = split_claims(reference)
    reference_terms = [_terms(sentence) for sentence in reference_sentences]
    results: list[ClaimResult] = []

    for claim in split_claims(answer):
        claim_terms = _terms(claim)
        if not claim_terms:
            results.append(ClaimResult(
                claim, "unsupported", [], 0.0,
                "This sentence does not contain specific factual terms to verify.",
            ))
            continue

        scores = [_overlap(claim_terms, terms) for terms in reference_terms]
        best_score = max(scores, default=0.0)
        best_indices = [i for i, score in enumerate(scores) if score == best_score and score > 0]
        evidence = [reference_sentences[i] for i in best_indices[:2]]

        polarity_conflict = any(
            scores[i] >= 0.7 and _is_negated(claim) != _is_negated(reference_sentences[i])
            for i in best_indices
        )
        if polarity_conflict:
            verdict = "contradicted"
            explanation = "A closely matching reference sentence has different negation."
        elif best_score >= 0.75:
            verdict = "supported"
            explanation = "At least 75% of the specific terms match one reference sentence."
        elif best_score >= 0.25:
            verdict = "partially_supported"
            explanation = "Some specific terms match the reference, while others are not grounded there."
        elif best_score == 0:
            verdict = "off_topic"
            explanation = "No specific terms in this claim overlap with the reference."
        else:
            verdict = "unsupported"
            explanation = "Only a small part of this claim matches the reference."

        results.append(ClaimResult(claim, verdict, evidence, round(best_score, 3), explanation))

    return results


def find_missing_facts(required_facts: list[str], answer: str) -> list[str]:
    """Flag listed facts whose core terms are not present in the answer.

    This is a keyword-presence check only. A listed fact may be mentioned while
    being misstated; claims in the answer should be checked separately for that.
    """
    answer_terms = _terms(answer)
    missing = []
    for fact in required_facts:
        fact_terms = _terms(fact)
        if fact_terms and _overlap(fact_terms, answer_terms) < 0.6:
            missing.append(fact)
    return missing
