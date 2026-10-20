"""Read-only exact-base and patch-applicability preflight."""

from __future__ import annotations

from pathlib import Path
import subprocess


def verify_exact_base_patch(
    repository: Path, *, expected_commit: str, patch_text: str
) -> None:
    """Reject a dirty or mismatched checkout before scoring a candidate."""
    repository = Path(repository)
    head = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if head != expected_commit:
        raise ValueError("candidate base does not match the frozen commit")
    status = subprocess.run(
        ["git", "-C", str(repository), "status", "--porcelain"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if status:
        raise ValueError("candidate base checkout is not clean")
    check = subprocess.run(
        ["git", "-C", str(repository), "apply", "--check", "-"],
        input=patch_text, capture_output=True, text=True,
    )
    if check.returncode:
        raise ValueError("candidate patch does not apply to the frozen base")
