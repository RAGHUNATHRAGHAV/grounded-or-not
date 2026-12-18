"""Explainable, deterministic claim verification using lexical evidence matching."""

from dataclasses import asdict, dataclass
from enum import Enum
import re
from typing import Iterable


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    CONFLICTING = "CONFLICTING"


@dataclass
class ClauseResult:
    claim: str
    verdict: Verdict
    supporting_evidence: list[str]
    explanation: str

    def to_dict(self) -> dict:
        result = asdict(self)
        result["verdict"] = self.verdict.value
        return result


@dataclass
class ClaimResult:
    claim: str
    verdict: Verdict
    clauses: list[ClauseResult]
    supporting_evidence: list[str]
    explanation: str

    def to_dict(self) -> dict:
        return {
            "claim": self.claim,
            "verdict": self.verdict.value,
            "clauses": [clause.to_dict() for clause in self.clauses],
            "supporting_evidence": self.supporting_evidence,
            "explanation": self.explanation,
        }


_STOP = {"the", "a", "an", "is", "are", "was", "were", "be", "been", "has", "have", "had", "do", "does", "did", "this", "that", "it", "of", "to", "in", "on", "at", "for", "by", "with", "as", "and", "but"}
_NEGATION = {"not", "never", "no", "without", "cannot", "cant"}
_CONTRAST = {"is", "are", "was", "were", "has", "have", "had", "can", "cannot", "does", "do", "did", "supports", "support", "created", "released", "landed", "known", "called"}


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if s.strip()]


def normalize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def extract_claims(text: str) -> list[str]:
    """Treat sentences as claims, splitting simple conjunctions into clauses."""
    claims = []
    for sentence in split_sentences(text):
        claims.extend(part.strip(" ,") for part in re.split(r"\s+(?:and|but|while|whereas)\s+", sentence, flags=re.I) if part.strip(" ,"))
    return claims


def _score(claim: str, sentence: str) -> tuple[float, bool, list[str]]:
    claim_tokens, evidence_tokens = normalize(claim), normalize(sentence)
    terms = [word for word in claim_tokens if word not in _STOP] or claim_tokens
    if not terms or not evidence_tokens:
        return 0.0, False, []
    present = [word for word in terms if word in evidence_tokens]
    coverage = len(present) / len(terms)
    claim_neg = any(word in _NEGATION for word in claim_tokens)
    evidence_neg = any(word in _NEGATION for word in evidence_tokens)
    negation_mismatch = claim_neg != evidence_neg
    claim_numbers = {word for word in claim_tokens if word.isdigit()}
    evidence_numbers = {word for word in evidence_tokens if word.isdigit()}
    number_mismatch = bool(claim_numbers and evidence_numbers and claim_numbers.isdisjoint(evidence_numbers))
    # Only call contradiction when the same core proposition is mentioned and
    # the polarity or an explicit numeric value differs.
    core_claim = {word for word in terms if word not in _CONTRAST and not word.isdigit()}
    core_evidence = {word for word in evidence_tokens if word not in _STOP and word not in _CONTRAST and not word.isdigit()}
    same_subject = bool(core_claim) and len(core_claim & core_evidence) / len(core_claim) >= 0.75
    explicit_conflict = same_subject and (negation_mismatch or number_mismatch)
    return coverage, explicit_conflict, present


def _verify_clause(clause: str, sentences: list[str]) -> ClauseResult:
    scores = [(_score(clause, sentence), sentence) for sentence in sentences]
    conflicts = [sentence for (coverage, conflict, _), sentence in scores if conflict]
    if conflicts:
        return ClauseResult(clause, Verdict.CONFLICTING, conflicts,
                            "The reference explicitly contradicts the claim's polarity or numeric value.")
    claim_tokens = normalize(clause)
    content = [word for word in claim_tokens if word not in _STOP]
    # Require all content terms, including numbers and named entities. Requiring
    # one sentence to cover the clause prevents stitching unrelated fragments.
    full_matches = [sentence for (coverage, _, present), sentence in scores
                    if content and len(set(content) & set(present)) == len(set(content))]
    if full_matches:
        return ClauseResult(clause, Verdict.SUPPORTED, full_matches,
                            "A reference sentence contains every meaningful claim term.")
    return ClauseResult(clause, Verdict.NOT_SUPPORTED, [],
                        "No single reference sentence establishes every meaningful claim term; missing evidence is not proof of falsity.")


def verify(reference: str, claims: str | Iterable[str]) -> list[ClaimResult]:
    """Verify original claims, retaining independently verified clause results."""
    claim_list = split_sentences(claims) if isinstance(claims, str) else list(claims)
    sentences = split_sentences(reference)
    results = []
    for original in claim_list:
        clauses = extract_claims(original)
        clause_results = [_verify_clause(clause, sentences) for clause in clauses]
        verdicts = [item.verdict for item in clause_results]
        if Verdict.CONFLICTING in verdicts:
            verdict, explanation = Verdict.CONFLICTING, "At least one clause has explicit contradictory evidence."
        elif verdicts and all(item is Verdict.SUPPORTED for item in verdicts):
            verdict, explanation = Verdict.SUPPORTED, "Every clause is supported by reference evidence."
        elif Verdict.SUPPORTED in verdicts and Verdict.NOT_SUPPORTED in verdicts:
            verdict, explanation = Verdict.PARTIALLY_SUPPORTED, "Some clauses are supported and others lack evidence."
        else:
            verdict, explanation = Verdict.NOT_SUPPORTED, "No clause has supporting evidence; absence of evidence does not prove falsity."
        evidence = list(dict.fromkeys(sentence for item in clause_results if item.verdict is Verdict.SUPPORTED for sentence in item.supporting_evidence))
        results.append(ClaimResult(original, verdict, clause_results, evidence, explanation))
    return results
