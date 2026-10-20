from __future__ import annotations

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pace.attribution import classify_outcomes, derive_process_signals
from pace.models import CodePoint
from pace.observability import compute_observability
from pace.scoring.auxiliary import architecture_scope


class DiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.point = CodePoint("code_1", "required config field", "explicit", "symbol_exists",
                               "src/config.py", 2.0, symbol_name="stableFlag")
        self.result = {"point_id": "code_1", "verdict": "missing", "weight": 2.0,
                       "reasoning": "required symbol not found", "stage": "L0",
                       "reason_code": "HARD_CONTRACT_ABSENT",
                       "evidence": ["src/config.py: symbol absent"]}
        self.events = [
            {"step": 1, "kind": "edit", "path": "src/config.py", "status": "success"},
            {"step": 2, "kind": "command", "command": "pytest", "status": "failed"},
        ]

    def test_outcome_is_exclusive_and_weighted(self):
        output = classify_outcomes([self.result], [self.point])
        self.assertEqual("contract_or_target", output["point_symptoms"][0]["symptom"])
        self.assertEqual(2.0, output["point_symptoms"][0]["weighted_loss"])
        self.assertEqual("L0", output["point_symptoms"][0]["stage"])
        self.assertEqual("HARD_CONTRACT_ABSENT", output["point_symptoms"][0]["reason_code"])
        self.assertEqual(("src/config.py: symbol absent",),
                         output["point_symptoms"][0]["citations"])

    def test_process_signals_are_nonexclusive(self):
        output = derive_process_signals(events=self.events, points=[self.point],
                                        point_results=[self.result], candidate_patch="+TODO")
        present = {row["signal"] for row in output["signals"] if row["present"]}
        self.assertIn("verification_gap", present)
        self.assertIn("error_recovery_failure", present)
        self.assertIn("contract_alignment_failure", present)

    def test_observability_counts_patch_and_commands(self):
        patch = "--- a/x.py\n+++ b/x.py\n-old\n+new\n"
        output = compute_observability(self.events, candidate_patch=patch)
        self.assertEqual(1, output["verification_commands"])
        self.assertEqual(2, output["lines_changed"])

    def test_architecture_scope_includes_implicit_coverage(self):
        points = [
            CodePoint("code_1", "service", "derived", "scenario_judge", "src/service.py", 1.0),
            CodePoint("code_2", "config", "implicit", "scenario_judge", "src/config.py", 1.0,
                      is_implicit=True),
        ]
        output = architecture_scope(points, {"src/service.py": "def run(): pass"})
        self.assertEqual(0.0, output["implicit_coverage"])
        self.assertEqual(47.5, output["score"])


if __name__ == "__main__":
    unittest.main()
