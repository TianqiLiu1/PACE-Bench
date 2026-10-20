from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from pace.data_factory.pipeline import load_local_case, build_case_prd_evidence
from pace.models import CodePoint
from pace.workflow import prepare, construct, evaluate

CASE = ROOT / 'examples/anonymized/legacy_source_migration'


class WorkflowTests(unittest.TestCase):
    def test_real_case_keeps_document_and_later_clarification_separate(self):
        case = load_local_case(CASE)
        evidence = build_case_prd_evidence(case)
        self.assertTrue(evidence.selected_document)
        self.assertTrue(evidence.revisions)
        self.assertNotIn('activityId', evidence.selected_document['content'])
        self.assertTrue(any('activityId' in x for x in evidence.revisions))
        self.assertEqual('document_plus_user_clarifications', case.provenance['source_path'])
        self.assertFalse(evidence.provenance['patch_seen'])
        self.assertNotIn('queryNormalAddition', evidence.selected_document['content'])
        self.assertTrue(any('queryNormalAddition' in x for x in evidence.revisions))

    def test_prd_file_only_is_a_supported_input(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'task.md'
            source.write_text('Return the stored item.')
            report = prepare(source, Path(folder) / 'prepared')
            self.assertEqual(0, report['case']['source_inventory']['conversation_messages'])
            self.assertEqual(1, report['case']['source_inventory']['requirement_documents'])
            self.assertFalse(report['construction_inputs']['initial_user_request'])

    def test_full_workflow_boundaries_with_injected_model(self):
        seen = {}
        def model(stage, prompt):
            seen[stage] = prompt
            if stage == 'prd':
                return 'DRAFT ONLY'
            if stage == 'forward':
                return {'functional_points': [{'id': 'r1', 'description': 'return saved result'}]}
            if stage == 'reverse':
                return {'change_points': [{'id': 'd1', 'target_file': 'entry.py'}]}
            if stage == 'reconcile':
                return {'proposed_points': [{'point_id': 'p1', 'description': 'return saved result',
                    'target_file': 'entry.py', 'provenance': {'prd_point_ids': ['r1'], 'diff_point_ids': ['d1']}}]}
            return {'observations': []}
        result = construct('DOCUMENT_EVIDENCE', 'APPROVED_PRD', 'REFERENCE_PATCH', ['entry.py'], model)
        self.assertIn('APPROVED_PRD', seen['forward'])
        self.assertNotIn('REFERENCE_PATCH', seen['forward'])
        self.assertIn('REFERENCE_PATCH', seen['reverse'])
        self.assertNotIn('APPROVED_PRD', seen['reverse'])
        self.assertNotIn('DRAFT ONLY', seen['forward'])
        self.assertEqual(1, len(result['reconciliation']['code_points']))
        points = [CodePoint.from_dict(x) for x in json.loads((CASE/'code_points.json').read_text())['code_points']]
        report = evaluate(points, {}, model, events=[], candidate_patch='')
        self.assertEqual(17, report['functional']['summary']['missing'])
        self.assertEqual('complete', report['functional']['summary']['evaluation_status'])
        self.assertIn('weighted_loss_by_symptom', report['outcome_attribution'])
        self.assertIn('signals', report['process_signals'])
        self.assertIn('observations', report['quality_observations'])
        self.assertIn('actions_total', report['observability'])

    def test_missing_saved_judgments_do_not_call_a_service_or_drop_points(self):
        points = [CodePoint.from_dict(x) for x in json.loads((CASE/'code_points.json').read_text())['code_points']]
        report = evaluate(points, {'entry.py': 'def run(): return 1'}, None, checklists={})
        self.assertEqual(17, report['functional']['summary']['total'])
        self.assertEqual('incomplete', report['functional']['summary']['evaluation_status'])
        self.assertIsNone(report['functional']['summary']['functional_score'])
