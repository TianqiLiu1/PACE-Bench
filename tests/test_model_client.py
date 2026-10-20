from contextlib import contextmanager
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from pace.workflow import ModelClient, evaluate


class ModelClientTests(unittest.TestCase):
    def settings(self):
        return {'api': {'endpoint': 'SERVICE_ENDPOINT', 'style': 'responses'},
                'models': {'construction': 'construction-model', 'judge': 'judge-model'},
                'generation': {'max_output_tokens': 100, 'construction_max_output_tokens': 200}}

    @staticmethod
    @contextmanager
    def response(request, timeout):
        yield io.StringIO(json.dumps({'status': 'completed', 'output': [
            {'content': [{'type': 'output_text', 'text': '{"ok": true}'}]}]}))

    def test_model_roles_and_output_budgets_are_preserved(self):
        settings = self.settings()
        # Patch Request as well so no network endpoint is needed in the test.
        with patch.dict('os.environ', {'PACE_MODEL_API_KEY': 'unit'}), \
             patch('pace.workflow.Request') as request, \
             patch('pace.workflow.urlopen', side_effect=self.response):
            client = ModelClient(settings)
            self.assertTrue(client('forward', 'input')['ok'])
            body = json.loads(request.call_args.kwargs['data'])
            self.assertEqual(('construction-model', 200), (body['model'], body['max_output_tokens']))
            client('judge/p1', 'input')
            body = json.loads(request.call_args.kwargs['data'])
            self.assertEqual(('judge-model', 100), (body['model'], body['max_output_tokens']))
            self.assertNotIn('temperature', body)
            self.assertNotIn('reasoning', body)

    def test_incomplete_response_is_not_cached_as_a_valid_judgment(self):
        @contextmanager
        def incomplete(request, timeout):
            yield io.StringIO(json.dumps({'status': 'incomplete',
                'incomplete_details': {'reason': 'max_output_tokens'}, 'output': []}))
        with patch.dict('os.environ', {'PACE_MODEL_API_KEY': 'unit'}), \
             patch('pace.workflow.Request'), patch('pace.workflow.urlopen', side_effect=incomplete):
            client = ModelClient(self.settings())
            with self.assertRaisesRegex(RuntimeError, 'max_output_tokens'):
                client('judge/p1', 'input')
            self.assertNotIn('judge/p1', client.records)
            self.assertEqual('max_output_tokens', client.failures['judge/p1']['reason'])

    def test_base_mismatch_stops_before_model_calls(self):
        calls = []
        with self.assertRaisesRegex(ValueError, 'frozen base'):
            evaluate([], {}, lambda *args: calls.append(args),
                     expected_base_revision='expected', actual_base_revision='other')
        self.assertFalse(calls)

    def test_invalid_frozen_weights_stop_before_model_calls(self):
        from pace.models import CodePoint
        calls = []
        point = CodePoint('p1', 'behavior', 'explicit', 'scenario_judge', '', float('nan'))
        with self.assertRaisesRegex(ValueError, 'finite and positive'):
            evaluate([point], {}, lambda *args: calls.append(args))
        self.assertFalse(calls)
