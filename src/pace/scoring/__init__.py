"""Verifiability-stratified scoring primitives."""

from .aggregate import aggregate_functional_score
from .applicability import verify_exact_base_patch
from .pipeline import score_case

__all__ = ["aggregate_functional_score", "score_case", "verify_exact_base_patch"]

