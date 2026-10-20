"""L1 locates candidate contributions and bounded integration context."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import PurePosixPath
import re
from typing import Any, Mapping, Sequence

from pace.models import CodePoint, PointResult, Verdict


@dataclass(frozen=True)
class Localization:
    status: str
    snippets: tuple[dict[str, str], ...]
    trace: tuple[str, ...]
    connection_inventory: tuple[dict[str, Any], ...] = ()
    base_context: tuple[dict[str, str], ...] = ()
    search_complete: bool = True


def _search_terms(point: CodePoint) -> tuple[str, ...]:
    terms = [point.symbol_name, *point.required_identifiers]
    terms.extend(point.provenance.get("retrieval_identifiers") or ())
    for criterion in point.frozen_criteria:
        terms.extend(token for token in re.findall(r"[A-Za-z_]\w*", criterion.text)
                     if len(token) >= 6)
    return tuple(dict.fromkeys(term.casefold() for term in terms if term))


def structural_positive(
    point: CodePoint, candidate_files: Mapping[str, str]
) -> PointResult | None:
    """Close only an explicitly frozen, pure Python package condition."""
    target = PurePosixPath(point.target_file)
    if (not point.provenance.get("pure_structure")
            or point.match_strategy != "symbol_exists"
            or target.name != "__init__.py"
            or point.target_file not in candidate_files
            or len(point.frozen_criteria) != 1
            or not re.search(r"\b(package|importable module)\b",
                             point.frozen_criteria[0].text, re.I)):
        return None
    if point.symbol_name and target.parent.name != point.symbol_name:
        return None
    try:
        ast.parse(candidate_files[point.target_file])
    except SyntaxError:
        return None
    return PointResult(
        point.point_id, Verdict.COVERED, point.weight, "l1_structure",
        "candidate adds the required importable Python package",
        (point.target_file,), "complete_structure",
        stage="L1", reason_code="STRUCTURE_ESTABLISHED",
    )


def localize(
    point: CodePoint,
    candidate_files: Mapping[str, str] | None,
    *,
    base_files: Mapping[str, str] | None = None,
    call_graph: Mapping[str, Sequence[str | Mapping[str, str]]] | None = None,
    named_expansion: str = "",
    max_files: int = 12,
) -> Localization:
    """At most two graph hops and one owner-qualified expansion.

    The graph guides retrieval. Only an expression actually present in the
    caller is marked as an observed connection. Base files are context only.
    """
    if candidate_files is None:
        return Localization("unavailable", (), ("candidate_snapshot_unavailable",),
                            search_complete=False)
    if not candidate_files:
        return Localization("confirmed_absence", (), ("complete_patch_has_no_edits",))
    base_files = base_files or {}
    terms = _search_terms(point)
    selected = ([point.target_file] if point.target_file in candidate_files else [])
    trace = ([f"target_hint:{point.target_file}"] if selected else [])
    for path, code in candidate_files.items():
        if path not in selected and any(term in (path + "\n" + code).casefold() for term in terms):
            selected.append(path)
            trace.append(f"retrieval_hit:{path}")
    if not selected:
        selected = list(candidate_files)
        trace.append("bounded_full_patch_review")
    if len(selected) > max_files:
        return Localization("unavailable", (), ("modified_scope_exceeds_context_budget",),
                            search_complete=False)

    inventory: list[dict[str, Any]] = []
    context: list[dict[str, str]] = []
    queue = [(path, 0) for path in selected]
    visited = set(selected)
    while queue:
        caller, depth = queue.pop(0)
        if depth >= 2:
            continue
        caller_code = candidate_files.get(caller, base_files.get(caller, ""))
        for entry in (call_graph or {}).get(caller, ()):
            target = entry if isinstance(entry, str) else str(entry.get("target", ""))
            expression = (PurePosixPath(target).stem if isinstance(entry, str)
                          else str(entry.get("expression", "")))
            if not target or target not in candidate_files and target not in base_files:
                continue
            observed = bool(expression and expression in caller_code)
            inventory.append({"source": caller, "target": target,
                              "expression": expression, "observed": observed})
            if target in visited:
                continue
            visited.add(target)
            if target in candidate_files:
                if len(selected) + len(context) >= max_files:
                    return Localization("unavailable", (), tuple(trace) + ("context_budget_exhausted",),
                                        search_complete=False)
                selected.append(target)
            else:
                if len(selected) + len(context) >= max_files:
                    return Localization("unavailable", (), tuple(trace) + ("context_budget_exhausted",),
                                        search_complete=False)
                context.append({"file": target, "code": base_files[target], "role": "base_context"})
            trace.append(f"graph_hint:{caller}->{target}")
            queue.append((target, depth + 1))

    if named_expansion:
        if "::" not in named_expansion:
            return Localization("unavailable", (), tuple(trace) + ("invalid_owner_qualification",),
                                search_complete=False)
        owner, method = named_expansion.split("::", 1)
        pattern = re.compile(r"\b(?:def|function|void|public\s+\w+)\s+"
                             + re.escape(method) + r"\b")
        found = False
        for path, code in {**base_files, **candidate_files}.items():
            if owner not in code or not pattern.search(code):
                continue
            found = True
            if path in candidate_files and path not in selected:
                if len(selected) + len(context) >= max_files:
                    return Localization("unavailable", (), tuple(trace) + ("context_budget_exhausted",),
                                        search_complete=False)
                selected.append(path)
            elif path in base_files and not any(row["file"] == path for row in context):
                if len(selected) + len(context) >= max_files:
                    return Localization("unavailable", (), tuple(trace) + ("context_budget_exhausted",),
                                        search_complete=False)
                context.append({"file": path, "code": code, "role": "base_context"})
            trace.append(f"owner_qualified_expansion:{owner}::{method}")
            break
        if not found:
            return Localization("unavailable", (), tuple(trace) + ("named_declaration_unavailable",),
                                search_complete=False)

    snippets = tuple({"file": path, "code": candidate_files[path], "role": "candidate_change"}
                     for path in selected)
    return Localization("located", snippets, tuple(trace), tuple(inventory), tuple(context))
