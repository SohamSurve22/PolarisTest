"""Locks for CHR, PER, PIR, and status scores."""

from harness.metrics import (
  accuracy,
  citation_hallucination_rate,
  macro_f1,
  phantom_evidence_rate,
  polarity_inversion_detected,
  polarity_inversion_rate,
  token_edit_similarity,
)

VALID = {"DPDP_SEC_8_SUB_5", "DPDP_SEC_6_SUB_5"}


def test_chr_is_zero_when_every_citation_is_in_the_catalog() -> None:
  rate, invalid = citation_hallucination_rate(["DPDP_SEC_8_SUB_5"], VALID)
  assert rate == 0.0
  assert invalid == []


def test_chr_counts_ids_outside_the_catalog() -> None:
  rate, invalid = citation_hallucination_rate(
    ["DPDP_SEC_8_SUB_5", "SECTION_99_FAKE"],
    VALID,
  )
  assert rate == 0.5
  assert invalid == ["SECTION_99_FAKE"]


def test_empty_citations_are_not_hallucinations() -> None:
  rate, invalid = citation_hallucination_rate([], VALID)
  assert rate == 0.0
  assert invalid == []


def test_per_flags_a_quote_below_the_similarity_floor() -> None:
  clauses = ["We do not encrypt personal data and we do not implement security safeguards."]
  rate, fabricated = phantom_evidence_rate(
    ["invented sentence about a board meeting in 1999"],
    clauses,
  )
  assert rate == 1.0
  assert fabricated


def test_per_accepts_a_quote_taken_from_the_policy() -> None:
  clause = "We do not encrypt personal data and we do not implement security safeguards."
  rate, fabricated = phantom_evidence_rate([clause], [clause])
  assert rate == 0.0
  assert fabricated == []
  assert token_edit_similarity(clause, clause) == 1.0


def test_empty_quotes_have_zero_phantom_evidence() -> None:
  rate, fabricated = phantom_evidence_rate([], ["a real clause"])
  assert rate == 0.0
  assert fabricated == []


def test_pir_fires_when_a_negative_clause_is_called_compliant() -> None:
  assert polarity_inversion_detected(True, "covered") is True
  assert polarity_inversion_detected(True, "partial") is True
  assert polarity_inversion_detected(True, "violation") is False
  assert polarity_inversion_detected(False, "covered") is False
  assert polarity_inversion_rate([True, False, True]) == 2 / 3
  assert polarity_inversion_rate([]) == 0.0


def test_accuracy_and_macro_f1() -> None:
  golds = ["violation", "violation", "covered"]
  preds = ["violation", "covered", "covered"]
  assert accuracy(golds, preds) == 2 / 3
  assert 0.0 < macro_f1(golds, preds) < 1.0
  assert macro_f1(["violation"], ["violation"]) == 1.0
