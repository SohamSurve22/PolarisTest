"""Build the entity document analyze_document already accepts."""

from __future__ import annotations

from document_pipeline.models.clause import Clause
from document_pipeline.models.context import ContextualClause
from document_pipeline.models.entity import EntityClause, EntityDocument
from document_pipeline.models.metadata import DocumentFormat, DocumentMetadata, Span
from document_pipeline.models.semantic import ClassifiedClause, StructuralRole

from harness.models import TestCase


def document_from_case(case: TestCase) -> EntityDocument:
  entity_clauses = []
  for index, text in enumerate(case.clause_list(), start=1):
    clause = Clause(
      clause_id=f"S{index:03d}_C001",
      section_id=f"S{index:03d}",
      section_title=case.policy_name,
      document_id=case.id,
      document_type=DocumentFormat.TXT,
      clause_text=text,
      span=Span(start=0, end=len(text)),
    )
    classified = ClassifiedClause(
      clause=clause,
      role=StructuralRole.STATEMENT,
      confidence=1.0,
      classification_reason=[],
    )
    entity_clauses.append(
      EntityClause(contextual_clause=ContextualClause(classified_clause=classified), entities=[])
    )
  return EntityDocument(
    metadata=DocumentMetadata(
      document_id=case.id,
      filename=case.policy_name,
      format=DocumentFormat.TXT,
    ),
    entity_clauses=entity_clauses,
  )
