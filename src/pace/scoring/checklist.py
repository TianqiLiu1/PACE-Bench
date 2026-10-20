"""L2 binds cited semantic judgments to the frozen criterion identifiers."""

from __future__ import annotations

import json
import re
from typing import Any, Iterable

from pace.models import CodePoint, PointResult, Verdict
from pace.prompt_inventory import FUNCTIONAL_JUDGE, CHECKLIST_SCHEMA
from .localization import Localization


VALID_JUDGMENTS = {"covered", "partial", "missing"}


def build_judge_prompt(point: CodePoint, localization: Localization) -> str:
    criteria = [{"criterion_id": row.criterion_id, "text": row.text,
                 "severity": row.severity, "negative": row.negative}
                for row in point.frozen_criteria]
    package = {
        "description": point.description,
        "frozen_criteria": criteria,
        "allowed_alternatives": list(point.allowed_alternatives),
        "candidate_evidence": list(localization.snippets),
        "base_context": list(localization.base_context),
        "connection_inventory": list(localization.connection_inventory),
        "inspected_scope": list(localization.trace),
        "evidence_omissions": [] if localization.search_complete else ["inspection incomplete"],
    }
    return FUNCTIONAL_JUDGE + "\n\n" + CHECKLIST_SCHEMA + "\n\n" + json.dumps(package, indent=2)


def validate_checklist(
    point: CodePoint, items: Iterable[dict[str, Any]], localization: Localization
) -> list[dict[str, Any]]:
    expected = {item.criterion_id: item for item in point.frozen_criteria}
    if len(expected) != len(point.frozen_criteria):
        raise ValueError("duplicate frozen criterion ID")
    paths = {item["file"] for item in localization.snippets}
    checked: dict[str, dict[str, Any]] = {}
    for raw in items:
        criterion_id = str(raw.get("criterion_id") or "")
        if criterion_id not in expected or criterion_id in checked:
            raise ValueError("unknown or repeated criterion ID")
        criterion = expected[criterion_id]
        if "text" in raw and raw["text"] != criterion.text:
            raise ValueError("judge rewrote a frozen criterion")
        if "severity" in raw and raw["severity"] != criterion.severity:
            raise ValueError("judge changed frozen severity")
        judgment = str(raw.get("judgment") or "").lower()
        evidence = str(raw.get("evidence") or "").strip()
        cited = tuple(str(path) for path in raw.get("evidence_files") or ())
        if not cited:
            cited = tuple(path for path in sorted(paths)
                          if re.search(r"(?<![\w/.-])" + re.escape(path)
                                       + r"(?![\w/.-])", evidence))
        gaps = tuple(str(gap) for gap in raw.get("missing_parts") or ())
        if judgment in {"partial", "missing"} and not gaps and evidence:
            gaps = (evidence,)
        if judgment not in VALID_JUDGMENTS or not evidence:
            raise ValueError("invalid or uncited criterion judgment")
        if any(path not in paths for path in cited):
            raise ValueError("evidence cites a file outside candidate changes")
        if criterion.negative:
            observed = raw.get("observed_violation")
            if observed is None and judgment in {"covered", "missing"}:
                observed = judgment == "missing"
            if not isinstance(observed, bool):
                raise ValueError("negative condition requires explicit violation status")
            judgment = "missing" if observed else "covered"
        if judgment in {"covered", "partial"} and not cited:
            raise ValueError("positive credit requires cited candidate changes")
        if judgment != "covered" and not gaps:
            raise ValueError("non-covered judgment must identify the missing part")
        checked[criterion_id] = {
            "criterion_id": criterion_id, "judgment": judgment,
            "severity": criterion.severity, "evidence": evidence,
            "evidence_files": cited, "missing_parts": gaps,
        }
    if set(checked) != set(expected):
        raise ValueError("checklist does not cover every frozen criterion ID")
    return [checked[item.criterion_id] for item in point.frozen_criteria]


def derive_result(
    point: CodePoint,
    checklist: Iterable[dict[str, Any]],
    localization: Localization,
) -> PointResult:
    items = validate_checklist(point, checklist, localization)
    hard = [item for item in items
            if item["severity"] == "hard" and item["judgment"] == "missing"]
    partial = [item for item in items
               if item["judgment"] == "partial"
               or item["severity"] == "soft" and item["judgment"] == "missing"]
    verdict = Verdict.MISSING if hard else Verdict.PARTIAL if partial else Verdict.COVERED
    gaps = hard or partial
    reasoning = ("; ".join(f"{item['criterion_id']}: {', '.join(item['missing_parts'])}"
                           for item in gaps)
                 if gaps else "every frozen criterion is fulfilled")
    citations = tuple(f"{item['criterion_id']} => {item['evidence']}"
                      for item in items)
    return PointResult(
        point.point_id, verdict, point.weight, "l2_checklist", reasoning,
        citations, localization.status, stage="L2",
        reason_code=("CHECKLIST_HARD_MISS" if hard else
                     "CHECKLIST_PARTIAL" if partial else "CHECKLIST_COVERED"),
    )
