"""The released real-task contracts must preserve the runtime schema."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pace.models import CodePoint


class ReleasedContractTests(unittest.TestCase):
    def test_real_contracts_round_trip_without_hidden_defaults(self):
        path = ROOT / "examples/anonymized/legacy_source_migration/code_points.json"
        document = json.loads(path.read_text())
        ids = []
        for row in document["code_points"]:
            point = CodePoint.from_dict(row)
            self.assertEqual(row, json.loads(json.dumps(point.to_dict())))
            self.assertTrue(point.frozen_criteria)
            self.assertIn("requirement_refs", point.provenance)
            ids.extend(c.criterion_id for c in point.frozen_criteria)
        self.assertEqual(len(ids), len(set(ids)))
