# Executable context for the real task

**This is rewritten code, not the original repository.** The real task came from a Java backend. This small Python adaptation keeps the real field names, source-selection branches, shared filtering, and placement roles so the public evaluator can be exercised without internal dependencies.

It is a workflow fixture, not an accepted business reference patch or an agent result. Its judgments must not be used as paper benchmark results.

## Export inputs

From the repository root:

```bash
python3 examples/anonymized/legacy_source_migration/sandbox/export_inputs.py \
  --output /path/to/private/sandbox-inputs
```

The exporter executes checks for the fixed business type, optional activity binding, compensation parameters, usable-only filtering, and preservation of unrelated results. It writes candidate content, an illustrative reference diff, file metadata, and actual validation events. The reference fixture is deliberately rewritten for this sandbox.

## Run the complete workflow

After installing the package and editing your private settings:

```bash
pace run examples/anonymized/legacy_source_migration \
  --settings /path/to/private/settings.toml \
  --reference-patch /path/to/private/sandbox-inputs/reference_fixture.diff \
  --reference-files /path/to/private/sandbox-inputs/reference_files.json \
  --candidate-files /path/to/private/sandbox-inputs/candidate_files.json \
  --complete-files /path/to/private/sandbox-inputs/candidate_files.json \
  --events /path/to/private/sandbox-inputs/events.json \
  --candidate-patch /path/to/private/sandbox-inputs/reference_fixture.diff \
  --output /path/to/private/sandbox-results
```

The construction stage saves proposals and audit findings. Evaluation retains the real example's approved 17 contracts and original weights. A successful engineering run has exactly 17 final point results, finite scores, and no unresolved point. No fixed score is prescribed for this rewritten implementation.

For production evaluation, supply your actual candidate, reference, and verified repository base as described in the [workflow guide](../../../../docs/RUNNING.md).
