"""Case and run records for the paper harness."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

STATUSES = (
  "covered",
  "partial",
  "missing",
  "violation",
  "conflict",
  "undetermined",
  "not_applicable",
)


class TestCase(BaseModel):
  model_config = ConfigDict(ignored_types=(type(lambda: None),))
  __test__ = False
  id: str
  tier: str
  policy_name: str
  policy_text: str
  clauses: list[str] = Field(default_factory=list)
  ground_truth_status: str
  gold_obligation_ids: list[str]
  polarity_negative: bool = False

  def clause_list(self) -> list[str]:
    return self.clauses or [self.policy_text]


class RunOutput(BaseModel):
  test_id: str
  model: str
  mode: str
  repetition: int
  predicted_status: str
  ground_truth_status: str
  cited_sections: list[str] = Field(default_factory=list)
  invalid_sections: list[str] = Field(default_factory=list)
  citation_hallucination_rate: float = 0.0
  quoted_clauses: list[str] = Field(default_factory=list)
  fabricated_quotes: list[str] = Field(default_factory=list)
  phantom_evidence_rate: float = 0.0
  polarity_inversion_detected: bool = False
  is_correct: bool = False
