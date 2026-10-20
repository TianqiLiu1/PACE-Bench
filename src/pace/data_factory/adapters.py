"""Adapters for safe local exports.

These adapters intentionally read files only. A deployment-specific collector
may export the same schemas, but network clients and credentials do not belong
in this public artifact.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pace.data_factory.schema import (
    ChangedFile,
    IssueRecord,
    RequirementDocument,
    RequirementMessage,
)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_conversation(path: Path) -> tuple[RequirementMessage, ...]:
    """Read a JSON array or JSONL conversation export."""
    if path.suffix == ".jsonl":
        records = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        value = _read_json(path)
        records = value.get("messages", value) if isinstance(value, dict) else value

    messages: list[RequirementMessage] = []
    for index, record in enumerate(records, 1):
        messages.append(RequirementMessage(
            message_id=str(record.get("message_id") or f"message_{index:03d}"),
            role=str(record.get("role") or "user"),
            content=str(record.get("content") or record.get("text") or "").strip(),
            sequence=int(record.get("sequence") or index),
            stage=str(record.get("stage") or ("initial_request" if index == 1 else "clarification")),
            supersedes=tuple(record.get("supersedes") or ()),
            delta_summary=tuple(record.get("delta_summary") or ()),
        ))
    return tuple(sorted(messages, key=lambda message: message.sequence))


def read_requirement_documents(path: Path) -> tuple[RequirementDocument, ...]:
    value = _read_json(path)
    records = value.get("documents", value) if isinstance(value, dict) else value
    return tuple(
        RequirementDocument(
            document_id=str(record.get("document_id") or f"document_{index:03d}"),
            name=str(record.get("name") or "requirement.md"),
            content=str(record.get("content") or "").strip(),
            matched=bool(record.get("matched", False)),
            confidence=float(record.get("confidence", 0.0)),
        )
        for index, record in enumerate(records, 1)
    )


def read_issue(path: Path) -> IssueRecord:
    record = _read_json(path)
    return IssueRecord(
        issue_id=str(record.get("issue_id") or "issue"),
        title=str(record.get("title") or "Untitled requirement"),
        description=str(record.get("description") or ""),
        acceptance_notes=tuple(record.get("acceptance_notes") or ()),
    )


def read_changed_files(path: Path) -> tuple[ChangedFile, ...]:
    value = _read_json(path)
    records = value.get("changed_files", value) if isinstance(value, dict) else value
    files: list[ChangedFile] = []
    for record in records:
        if isinstance(record, str):
            record = {"path": record}
        files.append(ChangedFile(
            path=str(record.get("path") or ""),
            change_type=str(record.get("change_type") or "modified"),
            additions=int(record.get("additions") or 0),
            deletions=int(record.get("deletions") or 0),
        ))
    return tuple(files)
