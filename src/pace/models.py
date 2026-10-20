"""Small public schemas shared across construction, scoring, and diagnosis."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class Verdict(StrEnum):
    COVERED = "covered"
    PARTIAL = "partial"
    MISSING = "missing"
    SKIPPED = "skipped"


VERDICT_VALUE = {
    Verdict.COVERED: 1.0,
    Verdict.PARTIAL: 0.5,
    Verdict.MISSING: 0.0,
}


@dataclass(frozen=True)
class Criterion:
    criterion_id: str
    text: str
    severity: str = "hard"
    negative: bool = False

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Criterion":
        criterion = cls(
            criterion_id=str(value["criterion_id"]),
            text=str(value["text"]),
            severity=str(value.get("severity", "hard")),
            negative=bool(value.get("negative", False)),
        )
        if not criterion.criterion_id or not criterion.text or criterion.severity not in {"hard", "soft"}:
            raise ValueError("invalid frozen acceptance criterion")
        return criterion


@dataclass(frozen=True)
class CodePoint:
    point_id: str
    description: str
    source: str
    match_strategy: str
    target_file: str
    weight: float
    symbol_name: str = ""
    symbol_type: str = ""
    binary_criteria: tuple[str, ...] = ()
    semantic_criteria: tuple[str, ...] = ()
    required_identifiers: tuple[str, ...] = ()
    is_test: bool = False
    is_implicit: bool = False
    priority: str = "medium"
    provenance: dict[str, Any] = field(default_factory=dict)
    criteria: tuple[Criterion, ...] = ()
    allowed_alternatives: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "CodePoint":
        return cls(
            point_id=str(value["point_id"]),
            description=str(value["description"]),
            source=str(value.get("source", "derived")),
            match_strategy=str(value.get("match_strategy", "scenario_judge")),
            target_file=str(value.get("target_file", "")),
            weight=float(value.get("weight", 1.0)),
            symbol_name=str(value.get("symbol_name", "")),
            symbol_type=str(value.get("symbol_type", "")),
            binary_criteria=tuple(value.get("binary_criteria") or ()),
            semantic_criteria=tuple(value.get("semantic_criteria") or ()),
            required_identifiers=tuple(value.get("required_identifiers") or ()),
            is_test=bool(value.get("is_test", False)),
            is_implicit=bool(value.get("is_implicit", False)),
            priority=str(value.get("priority", "medium")),
            provenance=dict(value.get("provenance") or {}),
            criteria=tuple(Criterion.from_dict(item) for item in value.get("criteria") or ()),
            allowed_alternatives=tuple(value.get("allowed_alternatives") or ()),
        )

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["criteria"] = [asdict(item) for item in self.frozen_criteria]
        return value

    @property
    def frozen_criteria(self) -> tuple[Criterion, ...]:
        if self.criteria:
            return self.criteria
        texts = self.binary_criteria or self.semantic_criteria or (self.description,)
        return tuple(Criterion(f"{self.point_id}/criterion_{index:03d}", text)
                     for index, text in enumerate(texts, 1))


@dataclass(frozen=True)
class PointResult:
    point_id: str
    verdict: Verdict
    weight: float
    method: str
    reasoning: str
    evidence: tuple[str, ...] = ()
    localization_status: str = "located"
    stage: str = ""
    reason_code: str = ""

    @property
    def value(self) -> float | None:
        return VERDICT_VALUE.get(self.verdict)

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["verdict"] = self.verdict.value
        value["value"] = self.value
        return value


@dataclass(frozen=True)
class ToolEvent:
    step: int
    kind: str
    status: str = "unknown"
    command: str = ""
    path: str = ""
    query: str = ""
    summary: str = ""

    @classmethod
    def from_dict(cls, value: dict[str, Any], step: int | None = None) -> "ToolEvent":
        return cls(
            step=int(value.get("step", step or 0)),
            kind=str(value.get("kind") or value.get("type") or "other"),
            status=str(value.get("status") or "unknown"),
            command=str(value.get("command") or ""),
            path=str(value.get("path") or value.get("file") or ""),
            query=str(value.get("query") or value.get("pattern") or ""),
            summary=str(value.get("summary") or ""),
        )
