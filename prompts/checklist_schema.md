Input:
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
missing evidence before accepting the final checklist.
