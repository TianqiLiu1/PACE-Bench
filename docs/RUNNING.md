# Run the method

Install the package once with `python3 -m pip install -e .`. The `pace` command reads local exports and uses a model service configured by the caller.

## 1. Choose the input boundary

**Document plus clarifications.** The released real example uses a matched initial migration document, an initial user request, and later user clarifications:

```bash
pace prepare examples/anonymized/legacy_source_migration --output output/real-input
```

**PRD only.** A Markdown file is also accepted directly:

```bash
pace prepare /path/to/your/prd.md --output output/prd-input
```

Both commands write the source inventory, requirement evolution, a reconstruction prompt, and a conservative evidence rendering. Preparing input makes no model call. In the benchmark, the coding agent receives the approved final PRD and base repository; construction conversations and contracts remain outside agent input.

The released conversation JSON is a selected translated evidence bundle, not the complete original trace. The initial document does not include later-added `activityId` or result-isolation rules. These remain visible as later user clarifications.

## 2. Edit your settings

Copy [`settings.example.toml`](../settings.example.toml) to your own private settings file. Keep its secret value in the environment variable named by `api.key_env`.

| Setting | What the user supplies |
| :--- | :--- |
| `api.endpoint` | Complete endpoint for the Responses or Chat request |
| `api.style` | `responses` or `chat`, matching that endpoint |
| `api.key_env` | Environment-variable name holding the credential |
| `api.timeout_seconds` | Service timeout |
| `models.construction` | Model for PRD reconstruction, independent passes, reconciliation, and audit |
| `models.judge` | Judge model alias; the example names the manuscript's Opus-4.8 judge |
| `generation.max_output_tokens` | Judge output budget; default 8192 |
| `generation.construction_max_output_tokens` | Construction output budget; example 32768 |
| `generation.temperature` | Optional; omit to retain provider defaults |
| `generation.reasoning_effort` | Optional; omit to retain provider defaults |
| `execution.workers` | Maximum concurrent point requests; default 4 |

The workflow reports model names and generation settings. It does not write credentials or the service endpoint into its result report. It does not modify any existing local model configuration.

## 3. Construct candidate acceptance contracts

Provide the approved PRD, the accepted reference diff, and a JSON array of the files changed by that reference. The two extraction passes receive independent inputs.

```bash
pace construct /path/to/your/prd.md \
  --settings /path/to/private/settings.toml \
  --reference-patch /path/to/private/reference.diff \
  --reference-files /path/to/private/reference_files.json \
  --output output/construction
```

This runs reconstruction, PRD-only extraction, diff-only extraction, reconciliation, structural audit, and semantic audit. The new PRD draft does not silently replace the approved PRD. The output is a proposal for expert review. Requirement-only findings remain visible for that review.

After review, freeze the accepted criteria, IDs, alternatives, and weights in a `code_points.json` object with a `code_points` array. For an existing case, use its reviewed contracts directly.

## 4. Evaluate a candidate and diagnose its delivery

`candidate_files.json` maps repository-relative paths to candidate-modified post-patch content. Optional `complete_files.json` supplies a complete inspected snapshot; `base_files.json` supplies unchanged context. A call graph maps each caller file to target files with observed expressions. `events.json` contains actual read, edit, search, and verification events.

```bash
pace evaluate examples/anonymized/legacy_source_migration \
  --settings /path/to/private/settings.toml \
  --candidate-files /path/to/private/candidate_files.json \
  --complete-files /path/to/private/complete_files.json \
  --call-graph /path/to/private/call_graph.json \
  --events /path/to/private/events.json \
  --candidate-patch /path/to/private/candidate.diff \
  --repository /path/to/frozen/base-repository \
  --expected-base-revision FROZEN_REVISION \
  --output output/evaluation
```

With `--repository`, the CLI reads its HEAD and checks patch applicability against `--expected-base-revision` before model calls. The caller must reconstruct candidate exports on that same base. For an independently verified export without a local checkout, supply matching `--expected-base-revision` and `--actual-base-revision`. The Python preflight helper is `verify_exact_base_patch` in `pace.scoring.applicability`.

For a PRD-file input, also pass `--contracts /path/to/reviewed/code_points.json`. Without model calls, use `--checklists /path/to/saved/judge_checklists.json` to aggregate saved criterion judgments. A checklist does not stand in for code evidence: its criterion IDs and cited candidate paths are validated.

The workflow performs L0 checks, bounded L1 localization, L2 checklist judging, and at most one named evidence expansion. It writes functional results, weighted outcome attribution, semantic quality observations, artifact-quality proxies, process signals, and observability. Artifact-quality measures with unavailable expected locations or no unambiguous naming contract remain unscored. Missing trajectory data is marked unavailable. Unresolved points keep their weight and prevent a complete score; the command returns a nonzero status.

## 5. Run all stages together

Use `pace run` with the construction and evaluation arguments above. The case manifest supplies the approved PRD and frozen contracts, or provide `--approved-prd` and `--contracts` explicitly. This is useful when an already reviewed case needs the complete workflow executed. Construction proposals are saved for inspection; they never replace the supplied frozen evaluation contracts automatically.

Model responses can be saved and replayed with `--responses /path/to/saved/model_responses.json`. A replay checks processing of saved artifacts; it is distinct from a fresh online judgment.

## Frozen evaluation behavior

Covered, Partial, and Missing contribute 1, 0.5, and 0 under the frozen point weights. Complete delivery requires a score of at least 95 and zero Missing. L0 only proves violations; a narrow pure-package structural condition is the L1 positive exception. Behavioral credit requires semantic evidence. The current localizer uses a 12-file context budget, two graph hops, and one owner-qualified expansion. These rules live in the evaluator, rather than being mixed into service credentials or generation parameters.

For a self-contained software check, the real case also includes a [rewritten portable sandbox](../examples/anonymized/legacy_source_migration/sandbox/README.md) and an exporter.

The public real case includes requirement material and reviewed contracts. Its Java context is a rewritten reading aid, not original business code or a complete candidate repository. Supply your own candidate exports for an actual evaluation. Local engineering checks using rewritten code are not paper benchmark results.
