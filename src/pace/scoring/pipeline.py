"""L0 contract check, L1 evidence localization, L2 semantic checklist."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from pace.models import CodePoint, PointResult, Verdict
from .aggregate import aggregate_functional_score
from .checklist import derive_result
from .localization import localize, structural_positive
from .symbolic import symbol_check


def _unavailable(point: CodePoint, stage: str, reason: str) -> PointResult:
    return PointResult(
        point.point_id, Verdict.SKIPPED, point.weight, "evaluation_incomplete",
        reason, localization_status="unavailable", stage=stage,
        reason_code="EVIDENCE_UNAVAILABLE",
    )


def score_case(
    points: Iterable[CodePoint],
    *,
    candidate_files: Mapping[str, str] | None,
    checklists: Mapping[str, Sequence[dict[str, Any]] | Mapping[str, Any]],
    complete_post_patch_files: Mapping[str, str] | None = None,
    base_files: Mapping[str, str] | None = None,
    call_graph: Mapping[str, Sequence[str | Mapping[str, str]]] | None = None,
    expected_base_revision: str = "",
    actual_base_revision: str = "",
) -> dict[str, Any]:
    """Score a reconstructed candidate patch against frozen contracts.

    The caller supplies a complete post-patch snapshot to close L0 absence.
    A host that replays a Git patch must verify applicability to the stated
    base first. A missing piece of evaluator evidence blocks the case score.
    """
    points = list(points)
    if len({point.point_id for point in points}) != len(points):
        raise ValueError("duplicate Code Point ID")
    if expected_base_revision and actual_base_revision != expected_base_revision:
        raise ValueError("candidate was not reconstructed on the frozen base")
    results: list[PointResult] = []
    for point in points:
        if candidate_files is None:
            results.append(_unavailable(point, "L1", "candidate snapshot unavailable"))
            continue
        rejection = symbol_check(point, complete_post_patch_files)
        if rejection is not None:
            results.append(rejection)
            continue
        acceptance = structural_positive(point, candidate_files)
        if acceptance is not None:
            results.append(acceptance)
            continue
        location = localize(point, candidate_files, base_files=base_files, call_graph=call_graph)
        if location.status == "confirmed_absence":
            results.append(PointResult(
                point.point_id, Verdict.MISSING, point.weight, "l1_absence",
                "complete candidate patch has no implementation contribution",
                localization_status=location.status, stage="L1",
                reason_code="CANDIDATE_CONTRIBUTION_ABSENT",
            ))
            continue
        if location.status != "located":
            results.append(_unavailable(point, "L1", "; ".join(location.trace)))
            continue
        payload = checklists.get(point.point_id)
        if payload is None:
            results.append(_unavailable(point, "L2", "criterion checklist unavailable"))
            continue
        if isinstance(payload, Mapping):
            requested = tuple(payload.get("missing_evidence") or ())
            if requested:
                if len(requested) != 1:
                    results.append(_unavailable(point, "L1", "one named expansion permitted"))
                    continue
                location = localize(
                    point, candidate_files, base_files=base_files,
                    call_graph=call_graph, named_expansion=str(requested[0]),
                )
                if location.status != "located" or payload.get("remaining_missing_evidence"):
                    results.append(_unavailable(point, "L1", "; ".join(location.trace)))
                    continue
                payload = payload.get("targeted_pass")
            else:
                payload = payload.get("first_pass", payload.get("evidence_checklist"))
        try:
            if payload is None:
                raise ValueError("expanded checklist unavailable")
            results.append(derive_result(point, payload, location))
        except (ValueError, TypeError) as exc:
            results.append(_unavailable(point, "L2", str(exc)))
    return {
        "summary": aggregate_functional_score(results),
        "point_results": [result.to_dict() for result in results],
    }
