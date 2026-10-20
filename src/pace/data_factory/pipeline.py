"""Normalize several exported evidence sources into one StandardCase."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pace.construction.prd import PrdEvidence, build_prd_evidence
from pace.data_factory.adapters import (
    read_changed_files,
    read_conversation,
    read_issue,
    read_requirement_documents,
)
from pace.data_factory.schema import StandardCase, RequirementDocument


def load_local_case(input_dir: Path) -> StandardCase:
    """Load the provider-neutral files named by ``manifest.json``."""
    if input_dir.is_file():
        content = input_dir.read_text(encoding="utf-8").strip()
        if not content:
            raise ValueError("PRD file is empty")
        return StandardCase(
            schema_version="1.0", case_id=input_dir.stem, title=input_dir.stem,
            conversation=(), requirement_documents=(RequirementDocument(
                "provided_prd", input_dir.name, content, matched=True, confidence=1.0),),
            source_inventory={"conversation_messages": 0, "requirement_documents": 1,
                              "issues": 0, "changed_files": 0},
            provenance={"input_mode": "prd_file", "network_access": False,
                        "credentials_required": False, "changed_files_usage": "scope_validation_only"},
        )
    manifest = json.loads((input_dir / "manifest.json").read_text(encoding="utf-8"))
    sources = dict(manifest.get("sources") or {})

    conversation = (read_conversation(input_dir / sources["conversation"])
                    if sources.get("conversation") else ())
    documents = (
        read_requirement_documents(input_dir / sources["requirement_documents"])
        if sources.get("requirement_documents")
        else ()
    )
    issue = read_issue(input_dir / sources["issue"]) if sources.get("issue") else None
    changed_files = (
        read_changed_files(input_dir / sources["changed_files"])
        if sources.get("changed_files")
        else ()
    )

    return StandardCase(
        schema_version="1.0",
        case_id=str(manifest["case_id"]),
        title=str(manifest.get("title") or (issue.title if issue else "Untitled requirement")),
        conversation=conversation,
        requirement_documents=documents,
        issue=issue,
        changed_files=changed_files,
        source_inventory={
            "conversation_messages": len(conversation),
            "requirement_documents": len(documents),
            "issues": int(issue is not None),
            "changed_files": len(changed_files),
        },
        provenance={
            **dict(manifest.get("provenance") or {}),
            "input_mode": "local_export",
            "network_access": False,
            "credentials_required": False,
            "changed_files_usage": "scope_validation_only",
        },
    )


def build_case_prd_evidence(case: StandardCase) -> PrdEvidence:
    """Apply the appendix evidence priority without exposing change metadata."""
    events = [
        {
            "role": message.role,
            "kind": "user_message" if message.role == "user" else "message",
            "stage": message.stage,
            "content": message.content,
        }
        for message in case.conversation
    ]
    documents = [
        {
            "name": document.name,
            "content": document.content,
            "confidence": document.confidence if document.matched else 0.0,
        }
        for document in case.requirement_documents
        if document.matched
    ]
    return build_prd_evidence(events, title=case.title, documents=documents)


def build_requirement_evolution(case: StandardCase) -> dict[str, Any]:
    """Expose every requirement turn and its declared delta for auditability."""
    phases: dict[str, int] = {}
    turns: list[dict[str, Any]] = []
    for message in case.conversation:
        if message.role != "user":
            continue
        phases[message.stage] = phases.get(message.stage, 0) + 1
        turns.append({
            "sequence": message.sequence,
            "message_id": message.message_id,
            "stage": message.stage,
            "supersedes": list(message.supersedes),
            "delta_summary": list(message.delta_summary),
            "full_text": message.content,
        })
    return {
        "case_id": case.case_id,
        "turn_count": len(turns),
        "stage_counts": phases,
        "explicit_supersession_count": sum(bool(turn["supersedes"]) for turn in turns),
        "delta_item_count": sum(len(turn["delta_summary"]) for turn in turns),
        "turns": turns,
    }
