from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pace.prompt_inventory import PROMPTS


class PromptInventoryTests(unittest.TestCase):
    def test_exported_prompts_match_appendix_inventory(self):
        for name, expected in PROMPTS.items():
            with self.subTest(name=name):
                actual = (ROOT / "prompts" / name).read_text(encoding="utf-8").strip()
                self.assertEqual(expected.strip(), actual)

    def test_inventory_covers_all_appendix_prompt_families(self):
        self.assertEqual(
            {
                "agent_task.md",
                "prd_standardization.md",
                "code_point_forward.md",
                "code_point_backward.md",
                "code_point_reconciliation.md",
                "semantic_audit.md",
                "semantic_judge.md",
                "checklist_schema.md",
                "quality_observations.md",
            },
            set(PROMPTS),
        )

    def test_exports_match_manuscript_checksums(self):
        source = json.loads((ROOT / "prompts/source_manifest.json").read_text())
        for name, row in source["prompts"].items():
            self.assertEqual(row["sha256"], hashlib.sha256(
                (ROOT / "prompts" / name).read_bytes()).hexdigest())

    def test_runtime_builders_fill_manuscript_placeholders(self):
        from pace.construction.code_points import (
            build_prd_only_prompt, build_diff_only_prompt,
            build_reconciliation_prompt,
        )
        forward = build_prd_only_prompt("Required behavior")
        backward = build_diff_only_prompt("REFERENCE_DIFF")
        reconciled = build_reconciliation_prompt(
            "Required behavior", [{"id": "req"}], [{"id": "change"}], ["src/main.py"])
        self.assertIn("Required behavior", forward)
        self.assertIn("REFERENCE_DIFF", backward)
        self.assertIn('"req"', reconciled)
        self.assertIn('"change"', reconciled)
        self.assertIn("src/main.py", reconciled)
        for placeholder in ("{requirement_view}", "{implementation_view}",
                            "{requirement_summary}", "{changed_file_list}"):
            self.assertNotIn(placeholder, reconciled)


if __name__ == "__main__":
    unittest.main()
