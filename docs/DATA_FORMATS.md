# Public Data Factory formats

The public Data Factory consumes only local exports. All paths in a manifest
are relative to that manifest's directory. A case may supply a requirement document alone, a conversation alone, or both.
A Markdown PRD file is also accepted directly by `load_local_case`.

## Manifest

```json
{
  "case_id": "case_001",
  "title": "Short task title",
  "sources": {
    "conversation": "conversation.jsonl",
    "requirement_documents": "requirement_documents.json",
    "changed_files": "changed_files.json"
  }
}
```

## Conversation or development trajectory

The adapter accepts a JSON array, `{"messages": [...]}`, or JSONL. The `role`,
`stage`, `supersedes`, and `delta_summary` fields are optional. Keeping them
makes requirement evolution directly auditable.

```json
{
  "message_id": "user_002",
  "role": "user",
  "sequence": 2,
  "stage": "review_revision",
  "supersedes": ["user_001"],
  "delta_summary": [
    "Replace primitive parameters with a request object"
  ],
  "content": "Use a dedicated request object at the API boundary."
}
```

PACE retains the full text of every requirement-bearing user message. The
first user message defines the mainline; later messages are ordered
clarifications, revisions, or acceptance feedback.

## Requirement documents

```json
{
  "documents": [
    {
      "document_id": "doc_001",
      "name": "feature-requirement.md",
      "matched": true,
      "confidence": 0.95,
      "content": "# Feature\n\nThe implementation must ..."
    }
  ]
}
```

Only documents explicitly matched to the task are eligible for the highest
evidence priority. Unmatched documents may remain in the export for audit but
do not enter the standardization prompt.

## Optional issue export

An exported issue can be included when the source system has one. Add
"issue": "issue_export.json" to the manifest sources only in that case.

```json
{
  "issue_id": "issue_001",
  "title": "Add feature",
  "description": "Optional scope description",
  "acceptance_notes": []
}
```

The issue title validates scope only. Its description and acceptance notes do
not enter PRD reconstruction and cannot override a matched document or the
conversation. The public cases do not need an issue export.

## Changed-file metadata

```json
{
  "changed_files": [
    {
      "path": "src/FeatureService.java",
      "change_type": "modified",
      "additions": 42,
      "deletions": 7
    }
  ]
}
```

This source records scale and validates task scope. File names, counts, and
change types are excluded from requirement inference. Patch content belongs
only to the independent reverse Code-Point pass.

## Normalized `StandardCase`

`load_local_case` combines the exports into:

```json
{
  "schema_version": "1.0",
  "case_id": "case_001",
  "title": "Add feature",
  "conversation": [],
  "requirement_documents": [],
  "issue": null,
  "changed_files": [],
  "source_inventory": {
    "conversation_messages": 6,
    "requirement_documents": 2,
    "issues": 0,
    "changed_files": 5
  },
  "provenance": {
    "input_mode": "local_export",
    "network_access": false,
    "credentials_required": false,
    "changed_files_usage": "scope_validation_only"
  }
}
```

There is deliberately no endpoint, request header, access token, repository
credential, or provider-specific object in this schema.

## Frozen scoring contract

A Code Point contains an ID, requirement text, weight, permitted
alternatives, and criteria with stable IDs. Each criterion fixes its text,
severity, and polarity before judging. A target file or name is a retrieval
hint unless the PRD explicitly freezes it as a hard contract. Expert
business priority adjusts an initial verifiability weight before scoring.

The exported example uses `CodePoint.to_dict()` rather than a shortened display record:

| Paper concept | Runtime fields |
| :--- | :--- |
| Required behavior | `description`, `semantic_criteria` |
| Origin and traceability | `source`, `provenance` |
| Evidence retrieval | `target_file`, `symbol_name`, `provenance.retrieval_identifiers` |
| Mandated identifiers or locations | `required_identifiers`, `provenance.hard_target_file` |
| Permitted equivalent implementations | `allowed_alternatives` |
| Fixed acceptance checklist | `criteria[].criterion_id`, `text`, `severity`, `negative` |
| Importance and scoring | `weight`, `priority` |

The manuscript specifies these information roles, not a single literal JSON key layout. In the anonymized example, original repository paths are omitted and explicitly marked as redacted. This metadata does not change the point denominator or weight.

The scorer accepts candidate-modified files and an optional complete
post-patch snapshot. Only the complete snapshot can prove that a mandated
identifier is absent at L0. The supplied checklist must cite every frozen
criterion ID exactly once, name candidate evidence, and identify any
unfulfilled part. A missing declaration can request one owner-qualified
expansion. Unavailable evidence leaves the case score incomplete.

The real-task requirement view under `examples/anonymized` supplies a PRD and
weighted contracts. Candidate repository exports and judgments follow the
schemas above; original business code and internal identifiers are excluded.

## Supporting additional sources

An external collector should first export one of the schemas above. If a new
source carries requirement text, normalize it into either a requirement
document or an ordered conversation message and record its provenance. If it
only carries scope or implementation metadata, keep it outside requirement
inference. The public code does not embed collectors for private services.
