# Prompts from the arXiv manuscript

The nine prompt blocks below reproduce the English text in the latest arXiv manuscript appendix. Runtime task content is supplied separately by the caller. [Source checksums](source_manifest.json) bind each exported file to its appendix block; `src/pace/prompt_inventory.py` supplies the same text to the code.

| Appendix block | File |
| :--- | :--- |
| Agent task instruction | [agent_task.md](agent_task.md) |
| Requirement reconstruction | [prd_standardization.md](prd_standardization.md) |
| Requirement view: PRD only | [code_point_forward.md](code_point_forward.md) |
| Implementation view: reference diff only | [code_point_backward.md](code_point_backward.md) |
| Reconciliation and automated refinement | [code_point_reconciliation.md](code_point_reconciliation.md) |
| Contract audit | [semantic_audit.md](semantic_audit.md) |
| Functional judge: fixed criterion scope | [semantic_judge.md](semantic_judge.md) |
| Checklist schema for the complete protocol | [checklist_schema.md](checklist_schema.md) |
| Quality observations | [quality_observations.md](quality_observations.md) |

The appendix distinguishes automated reconciliation from final expert review: automated proposals use both requirement and reference-change views; requirement-only findings go to final expert review. A reference patch does not itself prove complete fulfillment.

One targeted evidence expansion may inspect a named owner-qualified method and same-owner helpers for at most two hops. Criterion IDs remain fixed. Unresolved evidence blocks completed aggregation; it is not converted into a failed implementation or removed from the denominator.

The checklist schema states the logical output contract. The Python adapter also accepts explicit `evidence_files` and `missing_parts`; when those are omitted, cited candidate paths and the missing-part explanation must be present in `evidence`.

Regenerate the Markdown files with `python3 scripts/export_prompts.py`, and verify them with the test suite. No provider configuration or business source code is included.
