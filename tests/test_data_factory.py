from __future__ import annotations

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pace.construction.prd import build_standardizer_prompt
from pace.data_factory.pipeline import (
    build_case_prd_evidence,
    build_requirement_evolution,
    load_local_case,
)


class DataFactoryTests(unittest.TestCase):
    def setUp(self):
        self.case = load_local_case(ROOT / "tests" / "fixtures" / "requirement_inputs")

    def test_reads_requirement_sources_without_optional_issue(self):
        self.assertEqual(4, self.case.source_inventory["conversation_messages"])
        self.assertEqual(1, self.case.source_inventory["requirement_documents"])
        self.assertEqual(0, self.case.source_inventory["issues"])
        self.assertEqual(2, self.case.source_inventory["changed_files"])
        self.assertFalse(self.case.provenance["network_access"])
        self.assertFalse(self.case.provenance["credentials_required"])

    def test_changed_files_never_enter_prd_evidence(self):
        evidence = build_case_prd_evidence(self.case)
        prompt = build_standardizer_prompt(evidence)
        self.assertNotIn("src/board_state.py", prompt)
        self.assertIn("show completed tasks", prompt)
        self.assertFalse(evidence.provenance["patch_seen"])
        self.assertEqual("task-board-requirement.md", evidence.selected_document["name"])

    def test_requirement_evolution_retains_all_turns(self):
        evolution = build_requirement_evolution(self.case)
        self.assertEqual(3, evolution["turn_count"])
        self.assertEqual(1, evolution["explicit_supersession_count"])
        self.assertEqual(3, evolution["delta_item_count"])
        self.assertTrue(all(turn["full_text"] for turn in evolution["turns"]))


if __name__ == "__main__":
    unittest.main()
