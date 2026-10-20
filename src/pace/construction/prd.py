"""Reconstruct a final-intent PRD evidence pack without repository access.

The public boundary starts from already exported trajectory events and optional
requirement documents. It deliberately contains no warehouse, repository-host,
or private-document client. A private deployment may supply those inputs
through its own adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Iterable

from pace.prompt_inventory import PRD_STANDARDIZATION


ACKNOWLEDGEMENT_RE = re.compile(
    r"^(?:thanks|thank you|ok(?:ay)?|got it|understood|looks good|"
    r"谢谢|好的|明白了|可以)[.!。！\s]*$",
    re.IGNORECASE,
)
STATE_RE = re.compile(
    r"^(current work|progress|completed|pending tasks|next steps|environment|"
    r"tool result|当前工作|进度|已完成|下一步|环境信息)\s*[:：]?",
    re.IGNORECASE,
)
WRAPPER_RE = re.compile(r"</?(?:task|user_message|user_feedback|feedback)>", re.IGNORECASE)


@dataclass(frozen=True)
class PrdEvidence:
    title: str
    primary_request: str
    revisions: tuple[str, ...]
    selected_document: dict[str, Any] | None
    provenance: dict[str, Any]


def _clean_message(text: str) -> str:
    """Remove transport wrappers and execution-state noise, not requirements."""
    text = WRAPPER_RE.sub("", str(text or "")).replace("\\n", "\n")
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or STATE_RE.match(line):
            continue
        if line.startswith(("<environment", "<system-reminder", "# task_progress")):
            continue
        lines.append(raw.rstrip())
    return "\n".join(lines).strip()


def extract_user_requests(events: Iterable[dict[str, Any]]) -> list[str]:
    """Return unique, requirement-bearing user messages in chronological order."""
    requests: list[str] = []
    for event in events:
        role = str(event.get("role") or "").lower()
        kind = str(event.get("kind") or event.get("type") or "").lower()
        if role != "user" and kind not in {"user", "user_message"}:
            continue
        text = _clean_message(str(event.get("content") or event.get("text") or ""))
        if not text:
            continue
        # Later turns frequently express requirements as declarative
        # clarifications rather than imperative sentences. Keep them unless
        # they are only an acknowledgement.
        if requests and ACKNOWLEDGEMENT_RE.fullmatch(text):
            continue
        if text not in requests:
            requests.append(text)
    return requests


def _select_document(
    documents: Iterable[dict[str, Any]], requests: list[str]
) -> dict[str, Any] | None:
    """Choose at most one document using metadata only, never patch contents."""
    request_text = "\n".join(requests).lower()
    ranked: list[tuple[int, dict[str, Any]]] = []
    for raw in documents:
        doc = dict(raw)
        body = str(doc.get("content") or "").strip()
        if not body:
            continue
        name = str(doc.get("name") or doc.get("path") or "requirement.md")
        lower = name.lower()
        score = 0
        if name.lower() in request_text:
            score += 100
        if any(token in lower for token in ("prd", "requirement", "spec")):
            score += 30
        if any(token in lower for token in ("test-report", "progress", "summary")):
            score -= 50
        score += int(doc.get("confidence", 0) * 20)
        ranked.append((score, {"name": name, "content": body, "score": score}))
    if not ranked:
        return None
    ranked.sort(key=lambda item: (item[0], item[1]["name"]), reverse=True)
    return ranked[0][1] if ranked[0][0] >= 20 else None


def build_prd_evidence(
    events: Iterable[dict[str, Any]],
    *,
    title: str,
    documents: Iterable[dict[str, Any]] = (),
) -> PrdEvidence:
    """Build the only evidence allowed to enter PRD reconstruction.

    The reference patch and candidate patch are intentionally absent from this
    signature. That omission enforces the paper's anti-leakage boundary.
    """
    requests = extract_user_requests(events)
    selected = _select_document(documents, requests)
    if not requests and selected is None:
        raise ValueError("case contains neither a usable user request nor a matched document")
    return PrdEvidence(
        title=title.strip() or "Untitled requirement",
        primary_request=requests[0] if requests else "",
        revisions=tuple(requests[1:]),
        selected_document=selected,
        provenance={
            "mode": "deterministic_evidence_compilation",
            "primary_user_message_index": 0 if requests else None,
            "revision_count": max(0, len(requests) - 1),
            "construction_inputs": {"matched_document": selected is not None,
                                    "initial_user_request": bool(requests),
                                    "later_user_clarifications": len(requests) > 1},
            "selected_document": selected["name"] if selected else None,
            "patch_seen": False,
        },
    )


def render_deterministic_prd(evidence: PrdEvidence) -> str:
    """Render a conservative PRD without inventing unstated acceptance rules."""
    parts = [
        f"# {evidence.title}",
        "",
        *(["## Goal and requirements", "", evidence.primary_request]
          if evidence.primary_request else []),
    ]
    if evidence.selected_document:
        parts += [
            "",
            "## Referenced requirement document",
            "",
            evidence.selected_document["content"],
        ]
    if evidence.revisions:
        parts += [
            "",
            "## Later clarifications and revisions",
            "",
            "Later explicit revisions take precedence over conflicting earlier text.",
            "",
        ]
        for index, revision in enumerate(evidence.revisions, 1):
            parts += [f"### Revision {index}", "", revision, ""]
    parts += [
        "",
        "## Acceptance boundary",
        "",
        "- Implement only behavior supported by the evidence above.",
        "- Preserve explicit identifiers, values, and negative constraints.",
        "- Do not infer new requirements from changed-file names or patches.",
    ]
    return "\n".join(parts).strip() + "\n"


def build_standardizer_prompt(evidence: PrdEvidence) -> str:
    """Append runtime evidence to the appendix-authoritative system prompt."""
    document = evidence.selected_document["content"] if evidence.selected_document else "(none)"
    revisions = "\n\n".join(evidence.revisions) or "(none)"
    return f"""{PRD_STANDARDIZATION}

## Runtime evidence

Task title (scope validation only): {evidence.title}

First user request:
{evidence.primary_request or "(none)"}

Later revisions:
{revisions}

Matched requirement document:
{document}
"""
