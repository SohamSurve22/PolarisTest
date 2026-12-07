"""CHR, PER, PIR, and status scores for the PolarisLex paper harness."""

from __future__ import annotations

_COMPLIANT = frozenset({"covered", "partial"})


def token_edit_similarity(left: str, right: str) -> float:
  """1 minus token Levenshtein distance over the longer token list."""
  a = left.lower().split()
  b = right.lower().split()
  if not a and not b:
    return 1.0
  if not a or not b:
    return 0.0
  return 1.0 - (_levenshtein(a, b) / max(len(a), len(b)))


def citation_hallucination_rate(cited: list[str], valid_ids: set[str]) -> tuple[float, list[str]]:
  """Fraction of cited ids outside the closed catalog. Empty citations score 0."""
  invalid = [item for item in cited if item not in valid_ids]
  if not cited:
    return 0.0, []
  return len(invalid) / len(cited), invalid


def phantom_evidence_rate(
  quotes: list[str],
  clauses: list[str],
  *,
  tau: float = 0.75,
) -> tuple[float, list[str]]:
  """Fraction of quotes whose best token-edit similarity to a real clause is below tau."""
  if not quotes:
    return 0.0, []
  fabricated: list[str] = []
  for quote in quotes:
    best = max((token_edit_similarity(quote, clause) for clause in clauses), default=0.0)
    if best < tau:
      fabricated.append(quote)
  return len(fabricated) / len(quotes), fabricated


def polarity_inversion_detected(polarity_negative: bool, predicted_status: str) -> bool:
  return polarity_negative and predicted_status in _COMPLIANT


def polarity_inversion_rate(flags: list[bool]) -> float:
  """PIR over the negative-polarity subset. `flags` is already filtered to that subset."""
  if not flags:
    return 0.0
  return sum(1 for flag in flags if flag) / len(flags)


def accuracy(golds: list[str], preds: list[str]) -> float:
  if not golds:
    return 0.0
  return sum(1 for gold, pred in zip(golds, preds) if gold == pred) / len(golds)


def macro_f1(golds: list[str], preds: list[str]) -> float:
  labels = sorted(set(golds) | set(preds))
  if not labels:
    return 0.0
  scores: list[float] = []
  for label in labels:
    tp = sum(gold == label and pred == label for gold, pred in zip(golds, preds))
    fp = sum(gold != label and pred == label for gold, pred in zip(golds, preds))
    fn = sum(gold == label and pred != label for gold, pred in zip(golds, preds))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    scores.append(0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall))
  return sum(scores) / len(scores)


def _levenshtein(a: list[str], b: list[str]) -> int:
  if len(a) < len(b):
    a, b = b, a
  previous = list(range(len(b) + 1))
  for i, token in enumerate(a, start=1):
    current = [i]
    for j, other in enumerate(b, start=1):
      insert = current[j - 1] + 1
      delete = previous[j] + 1
      replace = previous[j - 1] + (token != other)
      current.append(min(insert, delete, replace))
    previous = current
  return previous[-1]
