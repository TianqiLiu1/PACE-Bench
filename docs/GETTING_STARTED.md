# Getting started

The package requires Python 3.11 or newer and has no runtime dependencies.

```bash
python3 -m pip install -e .
```

## Run from the command line

```bash
pace prepare examples/anonymized/legacy_source_migration --output output/prepared
pace prepare /path/to/your/prd.md --output output/prd-only
```

Copy [`settings.example.toml`](../settings.example.toml) into a private settings file and edit the endpoint, model names, and credential environment-variable name. The [complete workflow guide](RUNNING.md) covers construction, online judging, saved judgments, exact-base inputs, attribution, and settings.

## Follow the real task

Start with the [anonymized benefit-service migration](../examples/anonymized/legacy_source_migration/README.md). Its construction source is the matched initial migration document plus the initial request and later user clarifications. The walkthrough connects a customer's benefit prompt to configuration, service queries, conversion, and filtering. Its standard English PRD and 17 weighted acceptance contracts preserve the real task's requirements under public role aliases.

## Prepare a candidate for evaluation

Fix the final PRD, acceptance contracts, weights, and repository base before running an agent. Give the agent the base repository and PRD. After execution, reconstruct the candidate's modified files and collect criterion-bound evidence. See [data formats](DATA_FORMATS.md) and [judge prompt templates](../prompts/README.md).

```python
import json
from pathlib import Path
from pace.models import CodePoint
from pace.scoring.pipeline import score_case

case = Path("examples/anonymized/legacy_source_migration")
contracts = json.loads((case / "code_points.json").read_text())
points = [CodePoint.from_dict(row) for row in contracts["code_points"]]

# Exports from your candidate repository and semantic judgment step.
candidate_files = json.loads(Path("candidate_files.json").read_text())
checklists = json.loads(Path("judge_checklists.json").read_text())
result = score_case(points, candidate_files=candidate_files, checklists=checklists)
```

`candidate_files.json` maps repository-relative paths to post-patch content. `judge_checklists.json` maps each point ID to judgments citing its frozen criterion IDs and candidate evidence. Use `point.frozen_criteria` to obtain those IDs before requesting judgments. The public requirement example has no distributed candidate code or precomputed judgments; these exports come from your own evaluation run.

For explicit constraints that depend on absence, pass a complete inspected post-patch snapshot through `complete_post_patch_files`. Missing or invalid evidence blocks a completed score rather than dropping a point's weight.

## Validate a change

```bash
python3 -m unittest discover -s tests -q
python3 scripts/audit_release.py
```

Unit-test fixtures live under `tests/fixtures`; the real task is the only showcased example.
