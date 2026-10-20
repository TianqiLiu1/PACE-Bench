"""Prompt text transcribed from the latest arXiv manuscript appendix."""
from __future__ import annotations

AGENT_TASK = """Implement all requirements in prd/prd.md, the final
requirement for this task.
Your current working directory is the repository root.
Run pwd first; do not assume /workspace.
Make the smallest complete production-code change that
fits the existing repository. Inspect existing patterns
before editing and run relevant tests where feasible.
Do not commit or read ground-truth artifacts.
Work directly in this repository without delegation.
Parallelize independent reads; serialize edits and tests.
Before finishing, inspect the final diff and remove
accidental or unrelated changes."""

PRD_STANDARDIZATION = """Turn the supplied evidence into a standalone PRD.
Use matched requirement documents and the user's request
to establish scope. Preserve later user clarifications
and explicit changes to the requirement.
Use task titles and changed-file metadata only to check
alignment; they must not create new requirements.

Rewrite progress statements as work to be implemented
from the base repository. Preserve supported business
rules, interfaces, values, and boundary conditions.
Do not make a name mandatory merely because generated
code introduced it. Do not invent business context or
acceptance conditions.

Return Markdown with supported sections: goals, scope,
functional requirements, business rules, technical
constraints, acceptance criteria, and open items.
Omit sections without evidence."""

FORWARD_EXTRACTION = """Read {prd} without reference-code access.
List each independently verifiable behavior required
by the document. Separate mandatory identifiers from
implementation choices left to the developer.
Do not infer requirements beyond the supplied evidence.
Return functional_points with description, specified
identifiers, implied changes, priority, and reasoning."""

REVERSE_EXTRACTION = """Read {file_diffs} without the requirement document.
Describe substantive changes file by file. Distinguish
new files from modifications and record relevant symbols.
Identify test files. Ignore formatting, comments, and
import-only changes. Do not invent business purpose.
Return change_points with target file, change type,
description, symbols, and test status."""

RECONCILIATION = """Compare {requirement_view} and {implementation_view}
using {requirement_summary} and {changed_file_list}.
Propose atomic acceptance conditions supported by the
requirement and evidenced in the accepted change.
Remove incidental refactoring and duplicate conditions.
Separate composite outcomes into verifiable units.

Record requirement source, retrieval hints, permitted
alternatives, and implementation constraints. For an
explicit symbolic contract, preserve its required
structure or interface value. Otherwise, names and paths
guide retrieval rather than define acceptance.
Submit candidates for final expert review."""

SEMANTIC_AUDIT = """Assess each candidate using only the standardized PRD,
accepted reference patch, and proposed Code Points.
A retained condition needs requirement support and
implementation evidence. File or symbol existence alone
does not prove a required behavior.
Flag duplicates, composite conditions, unsupported names,
incidental changes, and conflicts with the requirement.
Return cited evidence and a recommendation: keep, merge,
rewrite, or remove. Mark unresolved scope questions for
expert review rather than guessing."""

FUNCTIONAL_JUDGE = """Evaluate the supplied criteria using candidate evidence.
Preserve every criterion ID and its text. Do not add,
remove, merge, or rewrite acceptance conditions.
Judge candidate contributions; base code is context.
Accept equivalent implementations where the contract
permits them. Names alone do not establish behavior.

For every criterion, cite the declaration, behavior,
or integration edge that supports the judgment.
covered: the required behavior or structure is complete.
partial: a real contribution satisfies part of the
requirement; identify fulfilled and missing parts.
missing: the required behavior or structure is absent.
Do not treat uncertainty as partial implementation.

Preserve negative-condition polarity. For a prohibition,
absence of a violation in the inspected scope satisfies
the condition; an observed violation fails it.

If necessary code is unavailable, name the exact
owner::method or dependency in missing_evidence.
Do not infer missing implementation from unavailable
evidence. A single targeted expansion may supply it.
Return cited criterion judgments, not weights or scores."""

CHECKLIST_SCHEMA = """Input:
  description
  frozen_criteria: [{criterion_id, text}]
  candidate_evidence
  connection_inventory
  inspected_scope and evidence_omissions

Output:
  evidence_checklist: [
    {criterion_id, evidence, severity,
     judgment: covered|partial|missing}
  ]
  missing_evidence: [owner::method or dependency]

Weights and reference answers are not judge inputs.
The evaluator verifies criterion IDs and resolves
missing evidence before accepting the final checklist."""

QUALITY_OBSERVATIONS = """Compare candidate code with repository conventions and
the task's scope. Record naming, structure, error handling,
utility reuse, and style observations with code evidence.
For required tests, inspect whether delivered tests
exercise the expected behavior and assertions.
Keep these observations separate from functional scoring;
they do not replace the Code Point acceptance judgments."""

PROMPTS = {
    "agent_task.md": AGENT_TASK,
    "prd_standardization.md": PRD_STANDARDIZATION,
    "code_point_forward.md": FORWARD_EXTRACTION,
    "code_point_backward.md": REVERSE_EXTRACTION,
    "code_point_reconciliation.md": RECONCILIATION,
    "semantic_audit.md": SEMANTIC_AUDIT,
    "semantic_judge.md": FUNCTIONAL_JUDGE,
    "checklist_schema.md": CHECKLIST_SCHEMA,
    "quality_observations.md": QUALITY_OBSERVATIONS,
}
