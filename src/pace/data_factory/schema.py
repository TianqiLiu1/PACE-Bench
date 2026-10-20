"""Sanitized intermediate representation shared by all public input adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class RequirementMessage:
    message_id: str
    role: str
    content: str
    sequence: int
    stage: str = "clarification"
    supersedes: tuple[str, ...] = ()
    delta_summary: tuple[str, ...] = ()


@dataclass(frozen=True)
class RequirementDocument:
    document_id: str
    name: str
    content: str
    matched: bool = False
    confidence: float = 0.0


@dataclass(frozen=True)
class IssueRecord:
    issue_id: str
    title: str
    description: str = ""
    acceptance_notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ChangedFile:
    path: str
    change_type: str = "modified"
    additions: int = 0
    deletions: int = 0


@dataclass(frozen=True)
class StandardCase:
    """Provider-neutral case record.

    The record contains exported evidence only. It deliberately has no host,
    credential, request URL, repository checkout, or model-provider field.
    """

    schema_version: str
    case_id: str
    title: str
    conversation: tuple[RequirementMessage, ...]
    requirement_documents: tuple[RequirementDocument, ...] = ()
    issue: IssueRecord | None = None
    changed_files: tuple[ChangedFile, ...] = ()
    source_inventory: dict[str, int] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
