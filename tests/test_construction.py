from __future__ import annotations

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pace.construction.code_points import (
    admit_expert_reviewed_requirements, reconcile_and_validate,
    rescale_and_freeze_weights,
)
from pace.construction.audit import structural_audit
from pace.models import CodePoint


class ConstructionTests(unittest.TestCase):
    def test_requires_both_evidence_sides_and_reference_target(self):
        result = reconcile_and_validate(
            prd="Use exact flag stableFlag.",
            diff_files=["src/feature.py"],
            prd_points=[{"id": "req_1", "description": "flag"}],
            diff_points=[{"id": "chg_1", "description": "feature"}],
            proposed_points=[{
                "point_id": "code_1", "description": "flag exists", "target_file": "src/other.py",
                "provenance": {"prd_point_ids": ["req_1"], "diff_point_ids": ["chg_1"]},
            }],
        )
        self.assertEqual(0, len(result.code_points))
        self.assertIn("outside the reference diff", result.rejected[0]["reason"])

    def test_patch_only_symbol_is_not_a_strict_contract(self):
        result = reconcile_and_validate(
            prd="Support a stable feature flag.",
            diff_files=["src/feature.py"],
            prd_points=[{"id": "req_1", "description": "flag"}],
            diff_points=[{"id": "chg_1", "description": "feature"}],
            proposed_points=[{
                "point_id": "code_1", "description": "flag exists", "target_file": "src/feature.py",
                "match_strategy": "symbol_exists", "symbol_name": "patchInventedName",
                "provenance": {"prd_point_ids": ["req_1"], "diff_point_ids": ["chg_1"]},
            }],
        )
        self.assertEqual("scenario_judge", result.code_points[0].match_strategy)

    def test_business_weight_is_explicit_and_frozen(self):
        point = CodePoint("code_1", "behavior", "derived", "scenario_judge", "src/a.py", 1.0)
        frozen = rescale_and_freeze_weights([point], {"code_1": 1.5})[0]
        self.assertEqual(1.5, frozen.weight)
        self.assertTrue(frozen.provenance["weight_frozen"])
        self.assertEqual("code_1/criterion_001",
                         frozen.to_dict()["criteria"][0]["criterion_id"])

    def test_patch_only_required_identifiers_become_retrieval_hints(self):
        result = reconcile_and_validate(
            prd="Use exact flag StableFlag; route requests correctly.",
            diff_files=["src/feature.py"],
            prd_points=[{"id": "req_1", "description": "routing"}],
            diff_points=[{"id": "chg_1", "description": "feature"}],
            proposed_points=[{
                "point_id": "code_1", "description": "route requests",
                "target_file": "src/feature.py", "match_strategy": "symbol_exists",
                "symbol_name": "StableFlag",
                "required_identifiers": ["inventedHandler"],
                "provenance": {"prd_point_ids": ["req_1"], "diff_point_ids": ["chg_1"]},
            }],
        )
        point = result.code_points[0]
        self.assertEqual((), point.required_identifiers)
        self.assertEqual(("inventedHandler",), point.provenance["retrieval_identifiers"])
        self.assertFalse(point.provenance["hard_target_file"])

    def test_prd_only_requirement_needs_cited_expert_approval(self):
        prd = "When disabled, increment a fallback count."
        forward = [{"id": "req_1", "description": "increment a fallback count"}]
        base = reconcile_and_validate(prd=prd, diff_files=[],
                                      prd_points=forward, diff_points=[],
                                      proposed_points=[])
        self.assertEqual(1, len(base.unmet_prd_requests))
        decision = {
            "point_id": "code_1", "description": "Increment fallback count",
            "target_file": "src/counter.py", "source": "explicit",
            "requirement_evidence": "increment a fallback count",
            "prd_point_ids": ["req_1"], "expert_approved": True,
        }
        with self.assertRaises(ValueError):
            admit_expert_reviewed_requirements(base, prd=prd,
                                               prd_points=forward,
                                               approved_points=[{**decision, "expert_approved": False}])
        reviewed = admit_expert_reviewed_requirements(
            base, prd=prd, prd_points=forward, approved_points=[decision])
        self.assertEqual(1, len(reviewed.code_points))
        self.assertFalse(reviewed.unmet_prd_requests)
        self.assertFalse(structural_audit(reviewed.code_points, prd=prd,
                                          reference_diff_files=[]))


if __name__ == "__main__":
    unittest.main()
