"""Trajectory and patch metrics reported separately from functional score."""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

from pace.models import ToolEvent


VERIFY_RE = re.compile(r"\b(test|pytest|jest|vitest|mocha|gradle|mvn|compile|build|lint|typecheck|tsc)\b", re.I)


def _parse_patch(patch: str) -> dict[str, int]:
    files: set[str] = set()
    added = deleted = 0
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            files.add(line[6:])
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            deleted += 1
    return {
        "files_changed": len(files),
        "lines_added": added,
        "lines_deleted": deleted,
        "lines_changed": added + deleted,
    }


def compute_observability(
    events: Iterable[ToolEvent | Mapping[str, Any]], *, candidate_patch: str
) -> dict[str, Any]:
    """Compute counts only from supplied events; no hidden telemetry is inferred."""
    rows = [value if isinstance(value, ToolEvent) else ToolEvent.from_dict(dict(value), index)
            for index, value in enumerate(events, 1)]
    kinds = [row.kind.lower() for row in rows]
    edits = [row for row in rows if row.kind.lower() in {"edit", "write", "patch"}]
    verification = [row for row in rows if row.kind.lower() in {"verify", "test", "command"}
                    and VERIFY_RE.search(row.command or row.summary)]
    passed = [row for row in verification if row.status.lower() in {"passed", "success", "completed"}]
    failed = [row for row in verification if row.status.lower() in {"failed", "error", "timeout"}]
    last_edit = max((row.step for row in edits), default=-1)
    post_edit_verification = [row for row in verification if row.step > last_edit] if edits else []
    post_edit_self_check = [row for row in rows if row.step > last_edit and row.kind.lower() in {"read", "search"}]
    return {
        "actions_total": len(rows),
        "reads": kinds.count("read"),
        "searches": kinds.count("search"),
        "edits": len(edits),
        "verification_commands": len(verification),
        "verification_passed": len(passed),
        "verification_failed": len(failed),
        "post_edit_verification": bool(post_edit_verification),
        "post_edit_self_check": bool(post_edit_self_check),
        **_parse_patch(candidate_patch),
        "category": "observation",
    }
