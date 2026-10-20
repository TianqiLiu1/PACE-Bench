"""Blind-pass Code Point construction and deterministic reconciliation gates."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
from pathlib import PurePosixPath
import re
from typing import Any, Iterable

from pace.models import CodePoint
from pace.prompt_inventory import (
    FORWARD_EXTRACTION,
    RECONCILIATION,
    REVERSE_EXTRACTION,
)


WEIGHTS = {
    ("explicit", "symbol_exists"): 2.0,
    ("derived", "symbol_exists"): 1.5,
    ("explicit", "scenario_judge"): 1.5,
    ("derived", "scenario_judge"): 1.0,
    ("implicit", "symbol_exists"): 1.0,
    ("implicit", "scenario_judge"): 1.0,
}

ALLOWED_IMPORTANCE_MULTIPLIERS = {0.5, 1.0, 1.5, 2.0}


@dataclass(frozen=True)
class ReconciliationResult:
    code_points: tuple[CodePoint, ...]
    unmet_prd_requests: tuple[str, ...]
    diff_only_audit_clues: tuple[str, ...]
    rejected: tuple[dict[str, str], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "code_points": [point.to_dict() for point in self.code_points],
            "unmet_prd_requests": list(self.unmet_prd_requests),
            "diff_only_audit_clues": list(self.diff_only_audit_clues),
            "rejected": list(self.rejected),
        }


def rescale_and_freeze_weights(
    points: Iterable[CodePoint], importance_multipliers: dict[str, float]
) -> tuple[CodePoint, ...]:
    """Apply reviewer-supplied business importance after reconciliation.

    This is an explicit human decision boundary. The synthesis model cannot
    choose the multiplier, and scoring consumes only the resulting frozen
    `CodePoint.weight` values.
    """
    frozen: list[CodePoint] = []
    for point in points:
        multiplier = float(importance_multipliers.get(point.point_id, 1.0))
        if multiplier not in ALLOWED_IMPORTANCE_MULTIPLIERS:
            raise ValueError(
                f"unsupported importance multiplier for {point.point_id}: {multiplier}"
            )
        provenance = {
            **point.provenance,
            "initial_weight": point.weight,
            "business_importance_multiplier": multiplier,
            "weight_frozen": True,
        }
        frozen.append(replace(
            point, weight=round(point.weight * multiplier, 4), provenance=provenance
        ))
    return tuple(frozen)


def build_prd_only_prompt(prd: str) -> str:
    """Forward pass: the model sees the PRD and never sees a patch."""
    return FORWARD_EXTRACTION.format(prd=prd)


def build_diff_only_prompt(reference_diff: str) -> str:
    """Backward pass: the model sees the reference diff and never sees the PRD."""
    return REVERSE_EXTRACTION.format(file_diffs=reference_diff)


def build_reconciliation_prompt(
    prd: str,
    functional_points: Iterable[dict[str, Any]],
    change_points: Iterable[dict[str, Any]],
    diff_files: Iterable[str],
) -> str:
    """Cross-adjudication prompt. Its output still passes deterministic gates."""
    return RECONCILIATION.format(
        requirement_view=json.dumps(list(functional_points), ensure_ascii=False),
        implementation_view=json.dumps(list(change_points), ensure_ascii=False),
        requirement_summary=prd,
        changed_file_list=json.dumps(list(diff_files)),
    )


def _identifier_in_prd(prd: str, identifier: str) -> bool:
    if not identifier:
        return False
    short = identifier.split("#")[-1].split(".")[-1].split("(")[0]
    return bool(re.search(r"(?<!\w)" + re.escape(short) + r"(?!\w)", prd))


def _is_test_file(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    return bool(
        re.search(
            r"(?:^test_.*|.*_(?:test|tests)|.*\.(?:test|spec))\."
            r"(?:java|kt|py|go|ts|tsx|js|jsx)$",
            name,
        )
        or "/__tests__/" in path.lower()
    )


def _normalize_point(raw: dict[str, Any], prd: str) -> CodePoint:
    source = str(raw.get("source") or "derived")
    strategy = str(raw.get("match_strategy") or "scenario_judge")
    symbol = str(raw.get("symbol_name") or "")
    identifiers = tuple(str(item) for item in raw.get("required_identifiers") or ())
    is_test = bool(raw.get("is_test")) or _is_test_file(str(raw.get("target_file") or ""))

    # A patch-derived symbol is a locator, not a requirement contract.
    if strategy == "symbol_exists" and not _identifier_in_prd(prd, symbol):
        strategy = "scenario_judge"
    hard_identifiers = tuple(item for item in identifiers if _identifier_in_prd(prd, item))
    if strategy != "symbol_exists":
        hard_identifiers = ()

    weight = 0.5 if is_test else WEIGHTS.get((source, strategy), 1.0)
    provenance = dict(raw.get("provenance") or {})
    target = str(raw.get("target_file") or "")
    hard_value = provenance.get("hard_value")
    return CodePoint.from_dict({
        **raw,
        "source": source,
        "match_strategy": strategy,
        "weight": weight,
        "is_test": is_test,
        "required_identifiers": hard_identifiers,
        "binary_criteria": raw.get("binary_criteria") or [str(raw.get("description") or "")],
        "provenance": {
            **provenance,
            "hard_target_file": bool(provenance.get("hard_target_file") and target and target in prd),
            "requires_concrete_behavior": bool(
                provenance.get("requires_concrete_behavior") and strategy == "symbol_exists"
                and symbol and _identifier_in_prd(prd, symbol)),
            "hard_value": (hard_value if strategy == "symbol_exists" and
                           hard_value is not None and str(hard_value) in prd else None),
            "pure_structure": bool(provenance.get("pure_structure")
                                   and re.search(r"\bpackage\b", prd, re.I)),
            "retrieval_identifiers": tuple(item for item in identifiers if item not in hard_identifiers),
        },
    })


def reconcile_and_validate(
    *,
    prd: str,
    diff_files: Iterable[str],
    prd_points: Iterable[dict[str, Any]],
    diff_points: Iterable[dict[str, Any]],
    proposed_points: Iterable[dict[str, Any]],
) -> ReconciliationResult:
    """Enforce the construction invariants after model reconciliation.

    This is the anti-leakage and anti-hallucination gate for reconciled points:
    a proposal needs both independent provenance paths and a reference-diff
    target. Expert-reviewed PRD-only points use the separate admission step.
    Neither step accepts an evaluated candidate patch.
    """
    forward = {str(item["id"]): item for item in prd_points}
    backward = {str(item["id"]): item for item in diff_points}
    changed = {str(path).replace("\\", "/").lstrip("./") for path in diff_files}
    matched_forward: set[str] = set()
    matched_backward: set[str] = set()
    accepted: list[CodePoint] = []
    rejected: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    test_files: set[str] = set()

    for raw in proposed_points:
        point_id = str(raw.get("point_id") or "")
        provenance = dict(raw.get("provenance") or {})
        fids = [str(value) for value in provenance.get("prd_point_ids") or []]
        bids = [str(value) for value in provenance.get("diff_point_ids") or []]
        target = str(raw.get("target_file") or "").replace("\\", "/").lstrip("./")
        reason = ""
        if not point_id or point_id in seen_ids:
            reason = "missing or duplicate point_id"
        elif not fids or not all(value in forward for value in fids):
            reason = "no valid PRD-only support"
        elif not bids or not all(value in backward for value in bids):
            reason = "no valid diff-only support"
        elif target not in changed:
            reason = "target_file is outside the reference diff"
        elif not str(raw.get("description") or "").strip():
            reason = "empty acceptance description"

        if reason:
            rejected.append({"point_id": point_id or "<missing>", "reason": reason})
            continue

        point = _normalize_point({**raw, "target_file": target}, prd)
        if point.is_test and target in test_files:
            rejected.append({"point_id": point_id, "reason": "more than one point for one test file"})
            continue
        if point.is_test:
            test_files.add(target)
        if not point.binary_criteria and not point.semantic_criteria:
            rejected.append({"point_id": point_id, "reason": "no verifiable criterion"})
            continue

        seen_ids.add(point_id)
        matched_forward.update(fids)
        matched_backward.update(bids)
        accepted.append(point)

    unmet = tuple(
        str(forward[key].get("description") or key)
        for key in sorted(set(forward) - matched_forward)
    )
    clues = tuple(
        str(backward[key].get("description") or key)
        for key in sorted(set(backward) - matched_backward)
    )
    return ReconciliationResult(
        code_points=tuple(accepted),
        unmet_prd_requests=unmet,
        diff_only_audit_clues=clues,
        rejected=tuple(rejected),
    )


def admit_expert_reviewed_requirements(
    result: ReconciliationResult,
    *,
    prd: str,
    prd_points: Iterable[dict[str, Any]],
    approved_points: Iterable[dict[str, Any]],
) -> ReconciliationResult:
    """Admit a PRD-only requirement only after an explicit expert decision.

    Reference-diff evidence is intentionally optional here: an accepted patch
    may omit a requested behavior. This function never makes that decision
    automatically from the forward extraction.
    """
    forward = {str(item["id"]): str(item.get("description") or item["id"])
               for item in prd_points}
    accepted = list(result.code_points)
    seen = {point.point_id for point in accepted}
    reviewed_ids: set[str] = set()
    for raw in approved_points:
        evidence = str(raw.get("requirement_evidence") or "").strip()
        source_ids = tuple(str(x) for x in raw.get("prd_point_ids") or ())
        point_id = str(raw.get("point_id") or "")
        if (not raw.get("expert_approved") or not evidence or evidence not in prd
                or not source_ids or not set(source_ids) <= forward.keys() or not point_id
                or point_id in seen):
            raise ValueError("PRD-only admission requires a unique point and cited expert approval")
        point = _normalize_point({
            **raw,
            "provenance": {
                "prd_point_ids": source_ids,
                "expert_approved": True,
                "requirement_evidence": evidence,
            },
        }, prd)
        accepted.append(point)
        seen.add(point_id)
        reviewed_ids.update(source_ids)
    remaining = set(result.unmet_prd_requests) - {forward[item] for item in reviewed_ids}
    return replace(result, code_points=tuple(accepted),
                   unmet_prd_requests=tuple(sorted(remaining)))
