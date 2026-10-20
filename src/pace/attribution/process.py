"""Rule-based process signals from a frozen trajectory and patch."""

from __future__ import annotations

from collections import defaultdict
import re
from typing import Any, Iterable, Mapping

from pace.models import CodePoint, ToolEvent


VERIFY_RE = re.compile(r"\b(test|pytest|jest|vitest|mocha|gradle|mvn|compile|build|lint|typecheck|tsc)\b", re.I)
PLACEHOLDER_RE = re.compile(r"\b(TODO|FIXME|pass\b|not implemented|placeholder|stub)\b", re.I)
CONTRACT_RE = re.compile(r"identifier|symbol|field|parameter|signature|return|schema|constant|config", re.I)
INCOMPLETE_RE = re.compile(r"incomplete|partial|missing|not found|isolated|not wired|placeholder|stub", re.I)


def _events(values: Iterable[ToolEvent | Mapping[str, Any]]) -> list[ToolEvent]:
    return [value if isinstance(value, ToolEvent) else ToolEvent.from_dict(dict(value), index)
            for index, value in enumerate(values, 1)]


def derive_process_signals(
    *,
    events: Iterable[ToolEvent | Mapping[str, Any]],
    points: Iterable[CodePoint],
    point_results: Iterable[Mapping[str, Any]],
    candidate_patch: str,
) -> dict[str, Any]:
    """Return six non-exclusive, evidence-bearing candidate explanations."""
    rows = _events(events)
    points = list(points)
    results = list(point_results)
    emitted: dict[str, list[str]] = defaultdict(list)

    edits = [row for row in rows if row.kind.lower() in {"edit", "write", "patch"}]
    verification = [row for row in rows if row.kind.lower() in {"verify", "test", "command"}
                    and VERIFY_RE.search(row.command or row.summary)]
    failed = [row for row in rows if row.status.lower() in {"failed", "error", "timeout"}]
    successful_after_failure = any(
        later.step > failure.step and later.status.lower() in {"passed", "success", "completed"}
        for failure in failed for later in rows
    )

    if edits and not verification:
        emitted["verification_gap"].append("trajectory has edits but no verification command")
    elif verification and verification[-1].status.lower() in {"failed", "error", "timeout"}:
        emitted["verification_gap"].append(
            f"last verification at step {verification[-1].step} did not pass"
        )

    if failed and not successful_after_failure:
        emitted["error_recovery_failure"].append(
            f"failure at step {failed[-1].step} has no later successful recovery event"
        )

    noncovered = [row for row in results if str(row.get("verdict")) in {"partial", "missing"}]
    reasons = " ".join(str(row.get("reasoning") or row.get("reason") or "") for row in noncovered)
    if noncovered and (PLACEHOLDER_RE.search(candidate_patch) or INCOMPLETE_RE.search(reasons)):
        emitted["implementation_incomplete"].append(
            "non-covered point plus incomplete/placeholder evidence"
        )

    inspected = "\n".join(f"{row.path} {row.query} {row.command}" for row in rows
                            if row.kind.lower() in {"read", "search", "command"}).lower()
    missed_targets = sorted({point.target_file for point in points
                             if point.target_file and point.target_file.lower() not in inspected})
    if noncovered and missed_targets:
        emitted["context_retrieval_failure"].append(
            "expected targets not observed in read/search evidence: " + ", ".join(missed_targets[:4])
        )

    contract_points = {point.point_id for point in points
                       if point.match_strategy == "symbol_exists" or CONTRACT_RE.search(point.description)}
    contract_losses = [str(row.get("point_id")) for row in noncovered
                       if str(row.get("point_id")) in contract_points]
    if contract_losses:
        emitted["contract_alignment_failure"].append(
            "non-covered explicit contract points: " + ", ".join(contract_losses)
        )

    if edits:
        last_edit = max(row.step for row in edits)
        later_checks = [row for row in rows if row.step > last_edit and (
            row.kind.lower() in {"read", "search", "verify", "test"}
            or VERIFY_RE.search(row.command or row.summary)
        )]
        if not later_checks:
            emitted["final_self_check_gap"].append(
                f"no read/search/verification event after final edit at step {last_edit}"
            )

    ordered = (
        "verification_gap", "error_recovery_failure", "implementation_incomplete",
        "context_retrieval_failure", "contract_alignment_failure", "final_self_check_gap",
    )
    return {
        "signals": [
            {"signal": name, "present": bool(emitted[name]), "evidence": emitted[name]}
            for name in ordered
        ],
        "interpretation": "non-exclusive candidate explanations; inspect evidence before causal claims",
    }
