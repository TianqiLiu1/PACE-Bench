"""Executable workflow over local inputs and a caller-supplied model service."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import isfinite
import os
import subprocess
from pathlib import Path
import tomllib
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pace.attribution import classify_outcomes, derive_process_signals
from pace.construction.audit import build_semantic_audit_prompt, structural_audit
from pace.construction.code_points import (build_diff_only_prompt, build_prd_only_prompt,
    build_reconciliation_prompt, reconcile_and_validate)
from pace.construction.prd import (build_standardizer_prompt, render_deterministic_prd)
from pace.data_factory.pipeline import (load_local_case, build_case_prd_evidence,
                                      build_requirement_evolution)
from pace.models import CodePoint
from pace.observability import compute_observability
from pace.prompt_inventory import QUALITY_OBSERVATIONS
from pace.scoring.checklist import build_judge_prompt
from pace.scoring.applicability import verify_exact_base_patch
from pace.scoring.auxiliary import architecture_scope, naming_contract, syntax_check, test_delivery
from pace.scoring.localization import localize, structural_positive
from pace.scoring.pipeline import score_case
from pace.scoring.symbolic import symbol_check

Model = Callable[[str, str], Any]


def _json(text: str) -> Any:
    text = text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0]
    return json.loads(text)


class ModelClient:
    """OpenAI-compatible Responses or Chat API; credentials stay in memory."""
    def __init__(self, settings: dict[str, Any]):
        self.settings = settings
        self.records: dict[str, Any] = {}
        self.failures: dict[str, Any] = {}

    def __call__(self, stage: str, prompt: str) -> Any:
        api = self.settings['api']
        models = self.settings['models']
        generation = self.settings.get('generation', {})
        judging = stage.startswith(('judge/', 'quality'))
        name = models['judge' if judging else 'construction']
        budget = generation.get('max_output_tokens', 8192) if judging else generation.get(
            'construction_max_output_tokens', generation.get('max_output_tokens', 8192))
        if not name or not api.get('endpoint'):
            raise ValueError('Set api.endpoint and the required model names in your settings file')
        key = os.environ.get(api.get('key_env', 'PACE_MODEL_API_KEY'), '')
        if not key:
            raise ValueError('Model credential environment variable is not set')
        body: dict[str, Any] = {'model': name}
        is_json = stage != 'prd'
        instruction = '\n\nReturn one JSON object, without Markdown fences.' if is_json else ''
        if api.get('style', 'responses') == 'responses':
            body['input'] = [{'role': 'user', 'content': prompt + instruction}]
            body['max_output_tokens'] = budget
            if is_json:
                body['text'] = {'format': {'type': 'json_object'}}
            if generation.get('reasoning_effort'):
                body['reasoning'] = {'effort': generation['reasoning_effort']}
        elif api['style'] == 'chat':
            body['messages'] = [{'role': 'user', 'content': prompt + instruction}]
            body['max_tokens'] = budget
            if is_json:
                body['response_format'] = {'type': 'json_object'}
            if generation.get('reasoning_effort'):
                body['reasoning_effort'] = generation['reasoning_effort']
        else:
            raise ValueError('api.style must be responses or chat')
        if 'temperature' in generation:
            body['temperature'] = generation['temperature']
        request = Request(api['endpoint'], data=json.dumps(body).encode(), headers={
            'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=api.get('timeout_seconds', 180)) as response:
                result = json.load(response)
        except HTTPError as error:
            raise RuntimeError(f'{stage}: model service HTTP {error.code}') from None
        except (URLError, TimeoutError):
            raise RuntimeError(f'{stage}: model service connection or timeout error') from None
        if api.get('style', 'responses') == 'responses':
            if result.get('status') not in (None, 'completed'):
                reason = result.get('incomplete_details', {}).get('reason', 'unknown')
                reason = reason if reason in {'max_output_tokens', 'content_filter'} else 'unknown'
                self.failures[stage] = {'status': result.get('status'), 'reason': reason}
                raise RuntimeError(f'{stage}: incomplete model response ({reason})')
            text = ''.join(part.get('text', '') for item in result.get('output', [])
                           for part in item.get('content', []) if part.get('type') == 'output_text')
        else:
            choice = result['choices'][0]
            if choice.get('finish_reason') not in (None, 'stop'):
                raise RuntimeError(f'{stage}: incomplete model response')
            text = choice['message']['content']
        try:
            value = _json(text) if is_json else text.strip()
        except (ValueError, TypeError):
            raise RuntimeError(f'{stage}: invalid model output format') from None
        self.records[stage] = value
        return value


def prepare(case_dir: Path, output_dir: Path) -> dict[str, Any]:
    case = load_local_case(case_dir)
    evidence = build_case_prd_evidence(case)
    output_dir.mkdir(parents=True, exist_ok=True)
    bundle = {'case': case.to_dict(), 'prd_provenance': evidence.provenance,
              'construction_inputs': evidence.provenance['construction_inputs'],
              'requirement_evolution': build_requirement_evolution(case)}
    (output_dir / 'input_inventory.json').write_text(json.dumps(bundle, indent=2))
    (output_dir / 'prd_prompt.md').write_text(build_standardizer_prompt(evidence))
    (output_dir / 'prd_evidence.md').write_text(render_deterministic_prd(evidence))
    return bundle


def construct(prd_prompt: str, approved_prd: str, reference_patch: str,
              reference_files: list[str], model: Model) -> dict[str, Any]:
    draft = model('prd', prd_prompt)
    # The supplied approved PRD establishes scope, rather than the new draft.
    with ThreadPoolExecutor(max_workers=2) as pool:
        forward = pool.submit(model, 'forward', build_prd_only_prompt(approved_prd))
        reverse = pool.submit(model, 'reverse', build_diff_only_prompt(reference_patch))
        requirements = forward.result()['functional_points']
        changes = reverse.result()['change_points']
    for rows, prefix in ((requirements, 'req'), (changes, 'change')):
        for index, row in enumerate(rows, 1):
            row.setdefault('id', f'{prefix}_{index:03d}')
    proposal_prompt = build_reconciliation_prompt(approved_prd, requirements, changes, reference_files)
    proposal_prompt += '\n\nReturn proposed_points. Each point needs point_id, description, target_file, source, match_strategy, criteria, and provenance with prd_point_ids and diff_point_ids referring to the input IDs. Each criteria entry is an object with criterion_id, text, severity (hard or soft), and negative (boolean). Use only target_file values from the changed-file list.'
    proposals = model('reconcile', proposal_prompt)['proposed_points']
    reconciled = reconcile_and_validate(prd=approved_prd, diff_files=reference_files,
        prd_points=requirements, diff_points=changes, proposed_points=proposals)
    audit = model('audit', build_semantic_audit_prompt(prd=approved_prd,
        reference_patch=reference_patch, points=reconciled.code_points))
    return {'draft_prd': draft, 'requirement_view': requirements,
            'implementation_view': changes, 'reconciliation': reconciled.to_dict(),
            'structural_audit': structural_audit(reconciled.code_points,
                prd=approved_prd, reference_diff_files=reference_files),
            'semantic_audit': audit,
            'review_boundary': 'Proposals require expert review; evaluation uses the supplied frozen contracts.'}


def evaluate(points: list[CodePoint], candidate_files: dict[str, str] | None,
             model: Model | None, *, checklists: dict | None = None,
             complete_files: dict | None = None, base_files: dict | None = None,
             call_graph: dict | None = None, events: list | None = None,
             candidate_patch: str = '', workers: int = 4,
             expected_base_revision: str = '', actual_base_revision: str = '') -> dict[str, Any]:
    if len({p.point_id for p in points}) != len(points):
        raise ValueError('duplicate Code Point ID')
    if any(not isfinite(p.weight) or p.weight <= 0 for p in points):
        raise ValueError('point weights must be finite and positive')
    if expected_base_revision and actual_base_revision != expected_base_revision:
        raise ValueError('candidate was not reconstructed on the frozen base')
    provided = checklists is not None
    checklists = dict(checklists or {})
    def judge(point: CodePoint) -> tuple[str, Any] | None:
        if (provided or candidate_files is None or
            symbol_check(point, complete_files) is not None or
            structural_positive(point, candidate_files) is not None):
            return None
        location = localize(point, candidate_files, base_files=base_files, call_graph=call_graph)
        if location.status != 'located':
            return None
        if model is None:
            raise ValueError('Supply model settings or saved checklists')
        first = model('judge/' + point.point_id, build_judge_prompt(point, location))
        requested = first.get('missing_evidence') or []
        if not requested:
            return point.point_id, first
        if len(requested) != 1:
            return point.point_id, first
        expanded = localize(point, candidate_files, base_files=base_files,
                            call_graph=call_graph, named_expansion=requested[0])
        if expanded.status != 'located':
            return point.point_id, first
        second = model('judge/' + point.point_id + '/expanded', build_judge_prompt(point, expanded))
        return point.point_id, {'missing_evidence': requested,
            'targeted_pass': second.get('evidence_checklist'),
            'remaining_missing_evidence': second.get('missing_evidence') or []}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(judge, points):
            if row:
                checklists[row[0]] = row[1]
    score = score_case(points, candidate_files=candidate_files, checklists=checklists,
        complete_post_patch_files=complete_files, base_files=base_files, call_graph=call_graph,
        expected_base_revision=expected_base_revision, actual_base_revision=actual_base_revision)
    quality = ({'status': 'not_requested'} if model is None or candidate_files is None else
               model('quality', QUALITY_OBSERVATIONS + '\n\n' + json.dumps({
                   'candidate_files': candidate_files, 'base_context': base_files or {},
                   'required_test_points': [p.description for p in points if p.is_test]})))
    return {'functional': score, 'outcome_attribution': classify_outcomes(score['point_results'], points),
        'process_signals': ({'status': 'trajectory_unavailable'} if events is None else
            derive_process_signals(events=events, points=points,
                                  point_results=score['point_results'], candidate_patch=candidate_patch)),
        'quality_observations': quality,
        'artifact_quality': ({'status': 'candidate_unavailable'} if candidate_files is None else {
            'architecture_scope': architecture_scope(points, candidate_files),
            'naming_contract': naming_contract(points, candidate_files),
            'syntax_proxy': syntax_check(candidate_files),
            'test_delivery': test_delivery(points, candidate_files)}),
        'observability': ({'status': 'trajectory_unavailable'} if events is None else
            compute_observability(events, candidate_patch=candidate_patch)),
        'checklists': checklists}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'construct', 'run', 'evaluate'])
    parser.add_argument('case', type=Path)
    parser.add_argument('--settings', type=Path)
    parser.add_argument('--contracts', type=Path, help='Approved frozen Code Point JSON')
    parser.add_argument('--approved-prd', type=Path, help='Approved PRD overriding the case manifest')
    parser.add_argument('--output', type=Path, required=True)
    for name in ['reference-patch', 'reference-files', 'candidate-files', 'complete-files',
                 'base-files', 'call-graph', 'events', 'candidate-patch', 'checklists', 'repository']:
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--expected-base-revision', default='')
    parser.add_argument('--actual-base-revision', default='')
    parser.add_argument('--responses', type=Path, help='Replay saved stage responses instead of calling a service')
    args = parser.parse_args()
    prepare(args.case, args.output)
    if args.action == 'prepare':
        print('Prepared requirement evidence and reconstruction prompt.')
        return
    manifest = (json.loads((args.case / 'manifest.json').read_text())
                if args.case.is_dir() else {})
    if args.repository:
        if not args.expected_base_revision or not args.candidate_patch:
            parser.error('--repository requires --expected-base-revision and --candidate-patch')
        verify_exact_base_patch(args.repository, expected_commit=args.expected_base_revision,
                                patch_text=args.candidate_patch.read_text())
        observed = subprocess.check_output(
            ['git', '-C', str(args.repository), 'rev-parse', 'HEAD'], text=True).strip()
        if args.actual_base_revision and observed != args.actual_base_revision:
            raise ValueError('exported base revision differs from repository HEAD')
        args.actual_base_revision = observed
    if args.expected_base_revision and args.actual_base_revision != args.expected_base_revision:
        raise ValueError('candidate was not reconstructed on the frozen base')
    if args.action in {'run', 'evaluate'}:
        if not args.candidate_files:
            parser.error('--candidate-files is required for evaluation')
        if not args.contracts and not manifest.get('approved_contracts'):
            parser.error('evaluation requires --contracts or approved_contracts in the case manifest')
    settings = tomllib.loads(args.settings.read_text()) if args.settings else {}
    if args.responses:
        cached = json.loads(args.responses.read_text())
        model = lambda stage, prompt: cached[stage]
    else:
        model = ModelClient(settings) if args.settings else None
    read = lambda path, default=None: json.loads(path.read_text()) if path else default
    try:
        approved_prd = (args.approved_prd or
                        (args.case / manifest['approved_prd'] if manifest.get('approved_prd') else args.case))
        construction = None
        if args.action in {'run', 'construct'}:
            if model is None or not args.reference_patch or not args.reference_files:
                parser.error('construction requires settings/responses, --reference-patch, and --reference-files')
            construction = construct((args.output / 'prd_prompt.md').read_text(),
                approved_prd.read_text(), args.reference_patch.read_text(), list(read(args.reference_files)), model)
            (args.output / 'construction.json').write_text(json.dumps(construction, indent=2))
            if args.action == 'construct':
                if isinstance(model, ModelClient):
                    (args.output / 'model_responses.json').write_text(json.dumps(model.records, indent=2))
                print('Construction proposals written; final expert review is required before freezing contracts.')
                return
        if not args.candidate_files:
            parser.error('--candidate-files is required for evaluation')
        contracts_file = (args.contracts or
                          (args.case / manifest['approved_contracts'] if manifest.get('approved_contracts') else None))
        if contracts_file is None:
            parser.error('evaluation requires --contracts or approved_contracts in the case manifest')
        document = json.loads(contracts_file.read_text())
        points = [CodePoint.from_dict(row) for row in document['code_points']]
        report = evaluate(points, read(args.candidate_files), model,
            checklists=read(args.checklists), complete_files=read(args.complete_files),
            base_files=read(args.base_files), call_graph=read(args.call_graph), events=read(args.events),
            candidate_patch=args.candidate_patch.read_text() if args.candidate_patch else '',
            workers=settings.get('execution', {}).get('workers', 4),
            expected_base_revision=args.expected_base_revision, actual_base_revision=args.actual_base_revision)
        report['contracts_sha256'] = hashlib.sha256(contracts_file.read_bytes()).hexdigest()
        report['artifact_identity'] = {'expected_base_revision': args.expected_base_revision,
            'actual_base_revision': args.actual_base_revision,
            'candidate_files_sha256': hashlib.sha256(args.candidate_files.read_bytes()).hexdigest()}
        report['settings'] = {k: settings[k] for k in ['models', 'generation', 'execution'] if k in settings}
        if 'api' in settings:
            report['settings']['api'] = {k: settings['api'][k] for k in ['style', 'timeout_seconds']
                                          if k in settings['api']}
        report['construction'] = 'completed_with_supplied_reviewed_contracts' if construction is not None else 'frozen_contracts_supplied'
        (args.output / 'report.json').write_text(json.dumps(report, indent=2))
        status = report['functional']['summary']['evaluation_status']
        print('Workflow evaluation status:', status)
        if status != 'complete':
            raise SystemExit(2)
    finally:
        if isinstance(model, ModelClient):
            (args.output / 'model_responses.json').write_text(json.dumps(model.records, indent=2))
            if model.failures:
                (args.output / 'model_failures.json').write_text(json.dumps(model.failures, indent=2))


if __name__ == '__main__':
    main()
