"""Auxiliary artifact-quality dimensions; none affects functional ranking."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any, Iterable, Mapping

from pace.models import CodePoint
from .symbolic import strip_comments_and_strings


def _layer(path: str) -> str:
    lower = path.lower()
    name = PurePosixPath(path).name.lower()
    if "test" in name or "/tests/" in lower:
        return "test"
    for marker, layer in (
        ("controller", "entry"), ("service", "service"), ("manager", "service"),
        ("repository", "data"), ("dao", "data"), ("mapper", "data"),
        ("config", "config"), ("dto", "model"), ("model", "model"),
        ("component", "ui"), ("hook", "ui"),
    ):
        if marker in lower:
            return layer
    return "other"


def architecture_scope(points: Iterable[CodePoint], candidate_files: Mapping[str, str]) -> dict[str, Any]:
    """Measure expected-file and layer coverage, not subjective design quality."""
    points = list(points)
    expected = {point.target_file for point in points if point.target_file and not point.is_test}
    if not expected:
        return {"score": None, "category": "observation",
                "reason": "expected repository locations are unavailable"}
    implicit_expected = {
        point.target_file for point in points if point.is_implicit and not point.is_test
    }
    actual = {
        path for path in candidate_files
        if "test" not in PurePosixPath(path).name.lower()
        and PurePosixPath(path).suffix.lower() not in {".md", ".txt", ".rst"}
    }
    hits = expected & actual
    recall = len(hits) / len(expected) if expected else 0.0
    precision = len(hits) / len(actual) if actual else 0.0
    expected_layers = {_layer(path) for path in expected} - {"other", "test"}
    actual_layers = {_layer(path) for path in actual} - {"other", "test"}
    layer_coverage = len(expected_layers & actual_layers) / len(expected_layers) if expected_layers else 1.0
    base_score = 25.0 * recall + 15.0 * precision + 40.0 * layer_coverage
    implicit_coverage = (
        len(implicit_expected & actual) / len(implicit_expected) if implicit_expected else None
    )
    score = (
        base_score + 20.0 * implicit_coverage
        if implicit_coverage is not None
        else base_score / 80.0 * 100.0
    )
    return {"score": round(score, 1), "file_recall": recall, "file_precision": precision,
            "layer_coverage": layer_coverage, "implicit_coverage": implicit_coverage,
            "category": "observation"}


def naming_contract(points: Iterable[CodePoint], candidate_files: Mapping[str, str]) -> dict[str, Any]:
    strict = [point for point in points if point.match_strategy == "symbol_exists"
              and (point.symbol_name or point.required_identifiers) and not point.allowed_alternatives]
    if not strict:
        return {"score": None, "category": "observation", "reason": "no symbolic contracts"}
    code = "\n".join(strip_comments_and_strings(value) for value in candidate_files.values())
    hits = 0
    for point in strict:
        identifiers = [value for value in (point.symbol_name, *point.required_identifiers) if value]
        if identifiers and all(value.split("#")[-1].split(".")[-1].split("(")[0] in code for value in identifiers):
            hits += 1
    return {"score": round(100 * hits / len(strict), 1), "hit": hits, "total": len(strict),
            "category": "observation"}


def syntax_check(candidate_files: Mapping[str, str]) -> dict[str, Any]:
    """Lightweight parseability proxy for bracketed source languages."""
    checked = 0
    passed = 0
    errors: list[str] = []
    for path, raw in candidate_files.items():
        if PurePosixPath(path).suffix.lower() not in {".py", ".java", ".js", ".jsx", ".ts", ".tsx"}:
            continue
        checked += 1
        stack: list[str] = []
        pairs = {")": "(", "]": "[", "}": "{"}
        ok = True
        for char in strip_comments_and_strings(raw):
            if char in "([{":
                stack.append(char)
            elif char in ")]}" and (not stack or stack.pop() != pairs[char]):
                ok = False
                break
        ok = ok and not stack
        passed += int(ok)
        if not ok:
            errors.append(path)
    return {"score": round(100 * passed / checked, 1) if checked else None,
            "checked_files": checked, "errors": errors, "category": "observation"}


def test_delivery(
    points: Iterable[CodePoint],
    candidate_files: Mapping[str, str],
    *,
    content_judgment: float | None = None,
) -> dict[str, Any]:
    """30% awareness + 40% target + 30% optional checklist judgment."""
    expected = [point for point in points if point.is_test]
    if not expected:
        return {"score": None, "category": "observation", "reason": "tests not required"}
    tests = [path for path in candidate_files if "test" in PurePosixPath(path).name.lower()]
    awareness = 30.0 if tests else 0.0
    expected_stems = {PurePosixPath(point.target_file).stem.lower().replace("test", "") for point in expected}
    actual_stems = {PurePosixPath(path).stem.lower().replace("test", "") for path in tests}
    target = 40.0 * len(expected_stems & actual_stems) / len(expected_stems) if expected_stems else 0.0
    content = 30.0 * max(0.0, min(1.0, content_judgment)) if content_judgment is not None else 0.0
    return {"score": round(awareness + target + content, 1), "awareness": awareness,
            "target": round(target, 1), "content": round(content, 1),
            "content_status": "not_judged" if content_judgment is None else "judged",
            "category": "observation"}


def code_convention_observation(items: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate a constrained convention checklist as an observation only."""
    penalties = {"pass": 0.0, "minor": 0.5, "major": 1.0}
    rows = list(items)
    if not rows:
        return {"score": None, "category": "observation", "reason": "not judged"}
    applied = []
    for item in rows:
        judgment = str(item.get("judgment") or "").lower()
        if judgment not in penalties:
            raise ValueError(f"invalid convention judgment: {judgment}")
        applied.append(penalties[judgment])
    return {
        "score": round(100 * (1 - sum(applied) / len(applied)), 1),
        "items": len(rows),
        "category": "observation",
    }
