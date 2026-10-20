"""L0 closes only violations proved by a complete candidate scope."""

from __future__ import annotations

import ast
import json
import re
from typing import Mapping

from pace.models import CodePoint, PointResult, Verdict


def strip_comments_and_strings(text: str) -> str:
    pattern = re.compile(
        r"//[^\n]*|/\*.*?\*/|\#[^\n]*|'''(?:.|\n)*?'''|\"\"\"(?:.|\n)*?\"\"\"|"
        r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"",
        re.DOTALL,
    )
    return pattern.sub(lambda match: "\n" * match.group(0).count("\n") or " ", text)


def _present(code: str, identifier: str) -> bool:
    short = identifier.split("#")[-1].split(".")[-1].split("(")[0]
    return bool(short and re.search(r"(?<!\w)" + re.escape(short) + r"(?!\w)", code))


def _empty_python_implementation(code: str, identifier: str, symbol_type: str) -> bool:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    short = identifier.split("#")[-1].split(".")[-1].split("(")[0]
    kind = ast.ClassDef if symbol_type == "class" else (ast.FunctionDef, ast.AsyncFunctionDef)
    matches = [node for node in ast.walk(tree) if isinstance(node, kind) and node.name == short]
    if not matches:
        return False
    for node in matches:
        if node.decorator_list or isinstance(node, ast.ClassDef) and node.bases:
            return False
        body = [item for item in node.body
                if not isinstance(item, ast.Expr) or
                not isinstance(item.value, ast.Constant) or
                not isinstance(item.value.value, str)]
        if any(not isinstance(item, ast.Pass) and
               not (isinstance(item, ast.Expr) and
                    isinstance(item.value, ast.Constant) and item.value.value is Ellipsis)
               for item in body):
            return False
    return True


def _json_values(files: Mapping[str, str], key: str) -> tuple[list[object], bool]:
    values: list[object] = []
    parse_failed = False
    def collect(node: object) -> None:
        if isinstance(node, dict):
            values.extend(value for name, value in node.items() if name == key)
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)
    for path, code in files.items():
        if path.endswith(".json"):
            try:
                collect(json.loads(code))
            except json.JSONDecodeError:
                parse_failed = True
    return values, parse_failed


def symbol_check(
    point: CodePoint,
    complete_post_patch_files: Mapping[str, str] | None,
) -> PointResult | None:
    """Return Missing only for an absent PRD-mandated identifier.

    A complete post-patch snapshot is required to prove absence. The target
    file is a retrieval hint unless the PRD separately froze its location.
    Presence always defers to semantic judgment.
    """
    if point.match_strategy != "symbol_exists" or complete_post_patch_files is None:
        return None
    if point.allowed_alternatives:
        return None
    if point.provenance.get("pure_structure") and point.target_file in complete_post_patch_files:
        return None
    identifiers = tuple(dict.fromkeys(
        item for item in (point.symbol_name, *point.required_identifiers) if item
    ))
    if not identifiers:
        raise ValueError(f"{point.point_id}: symbolic contract has no frozen identifier")
    if point.provenance.get("hard_target_file"):
        code = strip_comments_and_strings(complete_post_patch_files.get(point.target_file, ""))
    else:
        code = "\n".join(strip_comments_and_strings(value)
                         for value in complete_post_patch_files.values())
    missing = [item for item in identifiers
               if not (item == point.symbol_name and point.provenance.get("hard_value") is not None)
               and not _present(code, item)]
    reason = ""
    code_name = ""
    if missing:
        reason = "PRD-mandated identifier absent from complete candidate scope: " + ", ".join(missing)
        code_name = "HARD_CONTRACT_ABSENT"
    elif point.provenance.get("requires_concrete_behavior"):
        files = ([complete_post_patch_files.get(point.target_file, "")]
                 if point.provenance.get("hard_target_file") else [])
        if files and all(_empty_python_implementation(value, point.symbol_name, point.symbol_type)
                         for value in files):
            reason = "PRD-mandated concrete implementation has an empty body"
            code_name = "EMPTY_CONCRETE_IMPLEMENTATION"
    if not reason and point.provenance.get("hard_value") is not None:
        values, parse_failed = _json_values(complete_post_patch_files, point.symbol_name)
        if not values and not parse_failed:
            reason = "PRD-mandated JSON protocol key absent from complete candidate scope"
            code_name = "HARD_CONTRACT_ABSENT"
        elif values and not parse_failed and all(
                str(value) != str(point.provenance["hard_value"]) for value in values):
            reason = "JSON protocol value conflicts with the frozen PRD contract"
            code_name = "PROTOCOL_VALUE_MISMATCH"
    if reason:
        return PointResult(
            point.point_id, Verdict.MISSING, point.weight, "l0_contract",
            reason, localization_status="complete_scope", stage="L0",
            reason_code=code_name,
        )
    return None
