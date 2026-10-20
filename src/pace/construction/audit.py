"""Structural audit and public semantic-audit prompt for Code Points."""

from __future__ import annotations

from typing import Any, Iterable
import json

from pace.models import CodePoint
from pace.prompt_inventory import SEMANTIC_AUDIT


def structural_audit(
    points: Iterable[CodePoint], *, prd: str, reference_diff_files: Iterable[str]
) -> list[dict[str, Any]]:
    """Return reproducible violations; an empty list is the structural pass."""
    files = set(reference_diff_files)
    findings: list[dict[str, Any]] = []
    for point in points:
        if point.target_file not in files and not point.provenance.get("expert_approved"):
            findings.append({"point_id": point.point_id, "issue": "target_outside_reference_diff"})
        if point.match_strategy == "symbol_exists" and point.symbol_name not in prd:
            findings.append({"point_id": point.point_id, "issue": "symbol_not_named_by_prd"})
        if not point.binary_criteria and not point.semantic_criteria:
            findings.append({"point_id": point.point_id, "issue": "missing_acceptance_criterion"})
    return findings


def build_semantic_audit_prompt(
    *, prd: str, reference_patch: str, points: Iterable[CodePoint]
) -> str:
    """Ask for evidence, not score optimization or benchmark rewriting."""
    # Keep all acceptance information without repeating the same text in
    # binary_criteria, semantic_criteria, and criteria.
    fields = ("point_id", "description", "source", "match_strategy", "target_file",
              "symbol_name", "required_identifiers", "criteria", "allowed_alternatives", "provenance")
    payload = [{key: value for key, value in point.to_dict().items()
                if key in fields and value not in ("", [], (), {})} for point in points]
    return SEMANTIC_AUDIT + "\n\n" + json.dumps({
        "standardized_prd": prd, "accepted_reference_patch": reference_patch,
        "proposed_code_points": payload,
        "output_schema": {"point_findings": [{"point_id": "input point ID",
            "recommendation": "keep|merge|rewrite|remove",
            "requirement_evidence": "concise cited requirement evidence",
            "patch_evidence": "concise cited implementation evidence",
            "issues": ["grounding, duplicates, atomicity, scope, or unsupported constraints"]}],
            "case_findings": ["missing acceptance items and scope conflicts"]},
    }, ensure_ascii=False, indent=2)
