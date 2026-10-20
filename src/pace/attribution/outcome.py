"""Fixed-priority classification of non-covered Code Point symptoms."""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

from pace.models import CodePoint, PointResult, Verdict


# Every loss receives exactly one symptom. The order is part of the method.
SYMPTOM_RULES = (
    (
        "contract_or_target",
        re.compile(
            r"required symbol|target_file|hard rule|strict/|symbol_exists|"
            r"mandated identifier|必需符号|硬规则",
            re.IGNORECASE,
        ),
    ),
    (
        "integration_or_registration",
        re.compile(
            r"integration|register|registration|main.?path|entry.?point|call.?chain|"
            r"delegate|isolated|not wired|接入|注册|主链路|入口|调用链|委派|孤立",
            re.IGNORECASE,
        ),
    ),
    (
        "test_or_verification",
        re.compile(
            r"test|assert|fixture|coverage|verification|validate|测试|断言|验证|校验",
            re.IGNORECASE,
        ),
    ),
)


def _result(
    value: PointResult | Mapping[str, Any]
) -> tuple[str, str, float, str, str, str, tuple[str, ...]]:
    if isinstance(value, PointResult):
        return (value.point_id, value.verdict.value, value.weight, value.reasoning,
                value.stage, value.reason_code, value.evidence)
    return (
        str(value.get("point_id") or ""),
        str(value.get("verdict") or value.get("status") or ""),
        float(value.get("weight", 1.0)),
        str(value.get("reasoning") or value.get("reason") or ""),
        str(value.get("stage") or ""),
        str(value.get("reason_code") or ""),
        tuple(str(item) for item in value.get("evidence") or ()),
    )


def classify_outcomes(
    results: Iterable[PointResult | Mapping[str, Any]],
    points: Iterable[CodePoint],
) -> dict[str, Any]:
    """Classify losses as observable symptoms, never as proven root causes."""
    point_by_id = {point.point_id: point for point in points}
    rows: list[dict[str, Any]] = []
    totals = {name: 0.0 for name, _ in SYMPTOM_RULES}
    totals["implementation_incomplete"] = 0.0

    for raw in results:
        point_id, verdict, weight, reasoning, stage, reason_code, citations = _result(raw)
        if verdict not in {Verdict.PARTIAL.value, Verdict.MISSING.value}:
            continue
        if point_id not in point_by_id:
            raise ValueError(f"result references unknown Code Point: {point_id}")
        # Appendix-B symptom grouping is based on the judge explanation. The
        # GT description is deliberately excluded to avoid classifying a loss
        # merely because a requirement mentions a contract, test, or route.
        context = reasoning
        symptom = "implementation_incomplete"
        rule = "fallback"
        for name, pattern in SYMPTOM_RULES:
            if pattern.search(context):
                symptom = name
                rule = f"first fixed-priority keyword match: {name}"
                break
        loss = weight * (0.5 if verdict == Verdict.PARTIAL.value else 1.0)
        totals[symptom] += loss
        rows.append({
            "point_id": point_id,
            "verdict": verdict,
            "symptom": symptom,
            "weighted_loss": round(loss, 4),
            "rule": rule,
            "stage": stage,
            "reason_code": reason_code,
            "citations": citations,
            "interpretation": "observable loss symptom; not a proven root cause",
        })

    return {
        "point_symptoms": rows,
        "weighted_loss_by_symptom": {key: round(value, 4) for key, value in totals.items()},
        "priority": [name for name, _ in SYMPTOM_RULES] + ["implementation_incomplete"],
    }
