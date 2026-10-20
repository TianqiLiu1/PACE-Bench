"""Deterministic scoring over a complete set of frozen Code Point verdicts."""

from __future__ import annotations

from collections import Counter
from math import isfinite
from typing import Any, Iterable

from pace.models import PointResult, Verdict


def aggregate_functional_score(results: Iterable[PointResult]) -> dict[str, Any]:
    rows = list(results)
    if len({row.point_id for row in rows}) != len(rows):
        raise ValueError("duplicate Code Point result")
    if any(not isfinite(row.weight) or row.weight <= 0 for row in rows):
        raise ValueError("point weights must be finite and positive")
    counts = Counter(row.verdict.value for row in rows)
    unresolved = [row for row in rows if row.verdict == Verdict.SKIPPED]
    total_weight = sum(row.weight for row in rows)
    skipped_weight = sum(row.weight for row in unresolved)
    complete = bool(rows) and not unresolved
    score = (round(100 * sum(row.weight * float(row.value) for row in rows) / total_weight, 2)
             if complete else None)
    return {
        "functional_score": score,
        "evaluation_status": "complete" if complete else "incomplete",
        "complete_delivery": score >= 95 and counts[Verdict.MISSING.value] == 0 if complete else None,
        "covered": counts[Verdict.COVERED.value],
        "partial": counts[Verdict.PARTIAL.value],
        "missing": counts[Verdict.MISSING.value],
        "skipped": counts[Verdict.SKIPPED.value],
        "total": len(rows),
        "total_weight": round(total_weight, 4),
        "skipped_weight": round(skipped_weight, 4),
    }
