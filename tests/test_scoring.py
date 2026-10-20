from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pace.models import CodePoint, Criterion
from pace.scoring.checklist import build_judge_prompt
from pace.scoring.localization import localize
from pace.scoring.pipeline import score_case
from pace.scoring.symbolic import symbol_check
from pace.scoring.applicability import verify_exact_base_patch


class ScoringTests(unittest.TestCase):
    def point(self, *, severity="hard", strategy="scenario_judge", symbol=""):
        return CodePoint(
            "code_1", "main path returns the result", "explicit", strategy,
            "src/main.py", 1.0, symbol_name=symbol,
            criteria=(Criterion("code_1/return", "main path returns the result", severity),),
        )

    def judgment(self, verdict, *, path="src/main.py"):
        return [{
            "criterion_id": "code_1/return", "judgment": verdict,
            "evidence": f"{path}: inspected main path",
            "evidence_files": [path],
            "missing_parts": ["result return is absent"] if verdict != "covered" else [],
        }]

    def test_hard_and_soft_misses_use_frozen_severity(self):
        for severity, expected in [("hard", "missing"), ("soft", "partial")]:
            with self.subTest(severity=severity):
                result = score_case(
                    [self.point(severity=severity)],
                    candidate_files={"src/main.py": "def run(): return None"},
                    checklists={"code_1": self.judgment("missing")},
                )
                self.assertEqual(expected, result["point_results"][0]["verdict"])
                self.assertEqual("complete", result["summary"]["evaluation_status"])

    def test_l0_never_covers_for_identifier_presence(self):
        point = self.point(strategy="symbol_exists", symbol="ExactFlag")
        code = {"src/main.py": "ExactFlag = True\ndef run(): pass"}
        self.assertIsNone(symbol_check(point, code))
        result = score_case([point], candidate_files=code,
                            complete_post_patch_files=code,
                            checklists={"code_1": self.judgment("missing")})
        self.assertEqual("missing", result["point_results"][0]["verdict"])

    def test_l0_requires_complete_scope_before_rejecting_identifier(self):
        point = self.point(strategy="symbol_exists", symbol="ExactFlag")
        code = {"src/main.py": "def run(): return None"}
        self.assertIsNone(symbol_check(point, None))
        result = score_case([point], candidate_files=code,
                            complete_post_patch_files=code,
                            checklists={"code_1": self.judgment("covered")})
        self.assertEqual("missing", result["point_results"][0]["verdict"])
        self.assertEqual("L0", result["point_results"][0]["stage"])

    def test_empty_concrete_method_is_a_conclusive_violation(self):
        point = CodePoint(
            "code_1", "process handles requests", "explicit", "symbol_exists",
            "src/main.py", 1.0, symbol_name="process", symbol_type="method",
            provenance={"hard_target_file": True, "requires_concrete_behavior": True},
        )
        files = {"src/main.py": "def process(request):\n    pass\n"}
        result = score_case([point], candidate_files=files,
                            complete_post_patch_files=files, checklists={})
        self.assertEqual("missing", result["point_results"][0]["verdict"])
        self.assertEqual("EMPTY_CONCRETE_IMPLEMENTATION",
                         result["point_results"][0]["reason_code"])

    def test_incompatible_json_protocol_value_is_missing(self):
        point = CodePoint(
            "code_1", "mode must be preview", "explicit", "symbol_exists",
            "config.json", 1.0, symbol_name="mode",
            provenance={"hard_value": "preview"},
        )
        files = {"config.json": '{"mode": "normal"}'}
        result = score_case([point], candidate_files=files,
                            complete_post_patch_files=files, checklists={})
        self.assertEqual("PROTOCOL_VALUE_MISMATCH",
                         result["point_results"][0]["reason_code"])
        self.assertIsNone(symbol_check(point, {"config.json": '{"mode": "preview"}'}))

    def test_file_hint_does_not_prohibit_equivalent_location(self):
        point = self.point()
        code = {"src/alternate.py": "def run(): return 'ready'"}
        result = score_case([point], candidate_files=code,
                            checklists={"code_1": self.judgment("covered", path="src/alternate.py")})
        self.assertEqual("covered", result["point_results"][0]["verdict"])
        self.assertEqual("L2", result["point_results"][0]["stage"])

    def test_empty_patch_is_missing_but_unavailable_patch_blocks_score(self):
        point = self.point()
        empty = score_case([point], candidate_files={}, checklists={})
        self.assertEqual(0.0, empty["summary"]["functional_score"])
        self.assertEqual("missing", empty["point_results"][0]["verdict"])
        unavailable = score_case([point], candidate_files=None, checklists={})
        self.assertIsNone(unavailable["summary"]["functional_score"])
        self.assertIsNone(unavailable["summary"]["complete_delivery"])
        self.assertEqual("incomplete", unavailable["summary"]["evaluation_status"])

    def test_bad_or_missing_checklist_never_drops_weight(self):
        point = self.point()
        code = {"src/main.py": "def run(): return 'ready'"}
        for checklist in (None, [{"criterion_id": "rewritten", "judgment": "covered",
                                   "evidence": "unbound", "evidence_files": ["src/main.py"]}]):
            with self.subTest(checklist=checklist):
                payload = {} if checklist is None else {"code_1": checklist}
                result = score_case([point], candidate_files=code, checklists=payload)
                self.assertIsNone(result["summary"]["functional_score"])
                self.assertEqual(1.0, result["summary"]["skipped_weight"])

    def test_negative_condition_keeps_polarity(self):
        point = CodePoint("code_1", "Do not log request bodies", "explicit",
                          "scenario_judge", "src/main.py", 1.0,
                          criteria=(Criterion("code_1/no_log", "Do not log request bodies",
                                              negative=True),))
        code = {"src/main.py": "def run(request): print(request.body)"}
        checklist = [{"criterion_id": "code_1/no_log", "judgment": "covered",
                      "observed_violation": True, "evidence": "src/main.py prints body",
                      "evidence_files": ["src/main.py"],
                      "missing_parts": ["the prohibition is violated"]}]
        result = score_case([point], candidate_files=code, checklists={"code_1": checklist})
        self.assertEqual("missing", result["point_results"][0]["verdict"])

    def test_graph_edge_needs_observed_caller_expression(self):
        point = self.point()
        files = {"src/main.py": "def run(): return helper()",
                 "src/helper.py": "def helper(): return 'ready'"}
        graph = {"src/main.py": [{"target": "src/helper.py", "expression": "helper("}]}
        located = localize(point, files, call_graph=graph)
        self.assertTrue(located.connection_inventory[0]["observed"])
        files["src/main.py"] = "def run(): return None"
        located = localize(point, files, call_graph=graph)
        self.assertFalse(located.connection_inventory[0]["observed"])

    def test_graph_context_respects_total_file_budget(self):
        point = self.point()
        files = {"src/main.py": "def run(): return helper()"}
        base = {"src/helper.py": "def helper(): return 'ready'"}
        graph = {"src/main.py": [{"target": "src/helper.py", "expression": "helper("}]}
        located = localize(point, files, base_files=base, call_graph=graph, max_files=1)
        self.assertEqual("unavailable", located.status)

    def test_one_named_expansion_retrieves_owner_but_not_unbounded_search(self):
        point = self.point()
        files = {"src/main.py": "def run(): return Owner().method()",
                 "src/owner.py": "class Owner:\n    def method(self): return 'ready'"}
        graph = {"src/main.py": [{"target": "src/owner.py", "expression": "Owner()"}]}
        payload = {"missing_evidence": ["Owner::method"],
                   "targeted_pass": self.judgment("covered", path="src/owner.py")}
        result = score_case([point], candidate_files=files, call_graph=graph,
                            checklists={"code_1": payload})
        self.assertEqual("covered", result["point_results"][0]["verdict"])
        payload["missing_evidence"] = ["Owner::method", "Other::method"]
        result = score_case([point], candidate_files=files, call_graph=graph,
                            checklists={"code_1": payload})
        self.assertIsNone(result["summary"]["functional_score"])

    def test_pure_package_exception_is_narrow(self):
        root = ROOT / "tests" / "fixtures" / "package_contract"
        point = CodePoint.from_dict(json.loads((root / "code_points.json").read_text())[0])
        files = json.loads((root / "candidate_files.json").read_text())
        result = score_case([point], candidate_files=files,
                            complete_post_patch_files=files, checklists={})
        self.assertEqual("covered", result["point_results"][0]["verdict"])
        self.assertEqual("L1", result["point_results"][0]["stage"])
        malformed = {**files, point.target_file: "def broken(:\n"}
        result = score_case([point], candidate_files=malformed,
                            complete_post_patch_files=malformed, checklists={})
        self.assertIsNone(result["summary"]["functional_score"])

    def test_manuscript_checklist_schema_runs_without_extra_output_fields(self):
        files = {"src/main.py": "def run(): return 'ready'"}
        for verdict in ("covered", "partial", "missing"):
            with self.subTest(verdict=verdict):
                evidence = ("src/main.py: the required result is returned" if verdict == "covered"
                            else "src/main.py: the required handling is incomplete or absent")
                payload = {"evidence_checklist": [{
                    "criterion_id": "code_1/return", "judgment": verdict,
                    "severity": "hard", "evidence": evidence,
                }]}
                result = score_case([self.point()], candidate_files=files,
                                    checklists={"code_1": payload})
                self.assertEqual(verdict, result["point_results"][0]["verdict"])
                self.assertEqual("complete", result["summary"]["evaluation_status"])

    def test_manuscript_positive_judgment_still_needs_candidate_citation(self):
        files = {"src/main.py": "def run(): return 'ready'"}
        payload = {"evidence_checklist": [{
            "criterion_id": "code_1/return", "judgment": "covered",
            "evidence": "src/other.py: behavior exists outside the inspected files",
        }]}
        result = score_case([self.point()], candidate_files=files,
                            checklists={"code_1": payload})
        self.assertIsNone(result["summary"]["functional_score"])

    def test_exact_base_mismatch_is_input_error(self):
        with self.assertRaises(ValueError):
            score_case([self.point()], candidate_files={}, checklists={},
                       expected_base_revision="frozen", actual_base_revision="other")

    def test_prompt_excludes_weights_and_reference_answer(self):
        point = self.point()
        point = CodePoint.from_dict({**point.to_dict(), "weight": 987.5})
        package = localize(point, {"src/main.py": "def run(): return 'ready'"})
        prompt = build_judge_prompt(point, package)
        self.assertIn("code_1/return", prompt)
        self.assertNotIn("987.5", prompt)

    def test_exact_base_patch_preflight(self):
        with tempfile.TemporaryDirectory() as root:
            repo = Path(root)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / "main.py").write_text("old\n")
            subprocess.run(["git", "-C", root, "add", "main.py"], check=True)
            subprocess.run(["git", "-C", root, "-c", "user.name=Example",
                            "-c", "user.email=example@example.invalid",
                            "commit", "-qm", "base"], check=True)
            head = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"],
                                           text=True).strip()
            patch = ("diff --git a/main.py b/main.py\n"
                     "--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@\n-old\n+new\n")
            verify_exact_base_patch(repo, expected_commit=head, patch_text=patch)
            with self.assertRaises(ValueError):
                verify_exact_base_patch(repo, expected_commit="wrong", patch_text=patch)
            with self.assertRaises(ValueError):
                verify_exact_base_patch(repo, expected_commit=head, patch_text=patch.replace("-old", "-other"))


if __name__ == "__main__":
    unittest.main()
