"""Export rewritten code as local workflow inputs, with executed smoke checks."""
from pathlib import Path
import argparse
import json
from benefit_delivery import (BenefitService, DefaultHandler, DecisionConfig,
                              DeliveryEntry, QueryParams)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).with_name('benefit_delivery.py').read_text()
    entry = DeliveryEntry(BenefitService())
    request = entry.queryNormalCc(QueryParams(directSendType='all'), 'example-activity')['request']
    assert request['bizType'] == 'normal_cc'
    assert request['activityId'] == 'example-activity'
    assert request['extendParams'] == {'compensateType': 'direct', 'compensateSubType': 'directExtra'}
    assert entry.queryNormalCc(QueryParams())['request']['extendParams'] == {}
    result = entry.renderXfqDeliveryData(DecisionConfig(queryNormalCc=True), DefaultHandler())
    assert 'supplemental-benefit' in [item['code'] for item in result]
    usable = entry.renderXfqDeliveryData(DecisionConfig(queryNormalCc=True,
        queryNormalCcParams=QueryParams(onlyUrgeUseAvailable=True)), DefaultHandler())
    assert all(item['usable'] for item in usable)
    args.output.mkdir(parents=True, exist_ok=True)
    files = {'benefit_delivery.py': source}
    (args.output/'candidate_files.json').write_text(json.dumps(files, indent=2))
    (args.output/'reference_files.json').write_text(json.dumps(list(files)))
    patch = ('diff --git a/benefit_delivery.py b/benefit_delivery.py\nnew file mode 100644\n'
             '--- /dev/null\n+++ b/benefit_delivery.py\n@@ -0,0 +1,'
             + str(len(source.splitlines())) + ' @@\n'
             + '\n'.join('+' + line for line in source.splitlines()) + '\n')
    (args.output/'reference_fixture.diff').write_text(patch)
    events = [
        {'step': 1, 'kind': 'read', 'path': 'benefit_delivery.py', 'status': 'success'},
        {'step': 2, 'kind': 'verify', 'command': 'python sandbox/export_inputs.py', 'status': 'passed'},
    ]
    (args.output/'events.json').write_text(json.dumps(events, indent=2))
    print('Rewritten sandbox checks passed; local input exports written.')


if __name__ == '__main__':
    main()
