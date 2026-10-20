# A real task, explained: migrate a benefit service without changing the customer experience

**Construction source: matched migration document + initial user request + later user clarifications.** The final PRD consolidates those sources. During benchmark execution, the coding agent receives the final PRD and base repository; it does not receive the construction conversation or Code Points.

A customer opens a campaign page. They may be invited to **claim a benefit**, receive one directly, or be prompted to **use a benefit they already hold**. Similar behavior exists on landing, promotion, and discovery pages.

The engineering task is to replace the legacy benefit query paths, including the additional-benefit path, with a unified service. The page behavior must stay correct, and an independent supplemental source must continue contributing results. That makes this an integration change across an existing system.

**This is an anonymized real benchmark task.** The [English PRD](prd.md) preserves the source requirements; the [17 Code Points](code_points.json) retain their original weights. Business and component labels are public aliases; contract fields retain the real source spelling. The conversation excerpts are selected translations of original messages.

## 1. Start with the original conversation

**User — translated excerpt:** “Read the code and background, then clarify the requirements first.” The initial task asks to migrate the existing delivery query to `renderNew`.

Later, the user adds two concrete constraints:

> `renderModuleVO` is already used by `queryRenderNew`. You need a new field.

> A strategy can query multiple sources. If you return early, will the other source results be ignored?

The agent's response distinguishes independent sources from migration targets. These clarifications become result isolation and selective replacement requirements in the final PRD.

Read the [selected original conversation](conversation.md), then the [simplified Java code context](code_context.md). The code context is rewritten for explanation and is not original business code.

For the customer, three concrete situations make that goal visible:

| Situation | Required experience | What implementation must connect |
| :--- | :--- | :--- |
| Campaign page; base benefit not yet claimed | Prompt to claim the base benefit | State → claim scope → conversion |
| Campaign page; base benefit already claimed | Prompt to use benefits from both categories | State → use scope `all` → conversion |
| Usable-only display enabled | Exclude unavailable use candidates | Configuration → shared filter → returned result |

The full PRD also covers direct grants and differences between the four entry points. These differences are acceptance requirements, even when a migration compiles and its service call succeeds.

## 2. Follow the change through the existing system

```mermaid
flowchart TD
    U[Customer opens one of four entry points] --> E[Existing decision entry]
    C[Enable flag and benefit controls] --> E
    E --> Q{Unified source enabled?}
    Q -->|Yes| N[Unified benefit service]
    Q -->|No| L[Legacy benefit queries]
    N --> X[Dedicated result context]
    X --> A[Separate new conversion path]
    L --> O[Existing legacy conversion path]
    A --> F[Shared claim / use / availability filter]
    F --> M[Placement response]
    O --> M
    S[Independent queryRenderNew source] --> M
    M --> V[Customer sees the required benefit action]
```

The unified path replaces the migrated legacy path. The supplemental path remains connected. Each placement also keeps its existing compatibility rules; discovery selection, for example, still needs benefit-code filtering, deduplication, and sorting.

## 3. Turn the PRD into checkable contracts

| Requirement | Code Point | Evidence needed from a candidate |
| :--- | :--- | :--- |
| New service is actually used | **CP-03** | The real decision entry reaches the new query branch |
| Other results survive the migration | **CP-14** | Conversion suppresses migrated legacy additions without discarding unrelated additions |
| Discovery behavior stays compatible | **CP-17** | The new conversion preserves availability checks, code filtering, deduplication, and ordering |

These three checks illustrate why delivery spans more than a new interface. The full set contains **17 weighted Code Points**, covering configuration, downstream requests, data isolation, filtering, and four adapter roles.

## 4. Review the delivered implementation

PACE binds each frozen contract to candidate evidence. Structural checks can establish an explicit violation; call relationships help locate the live path; semantic judgment checks the required behavior. Cited checklists feed deterministic Covered / Partial / Missing aggregation.

For CP-14, a reviewer follows the source-selection and conversion branches. If a new-source early return also discards supplemental results, the diagnosis identifies the affected coexistence requirement and the code path to inspect. Execution traces can then show whether the agent inspected that branch. This is a review question grounded in the real requirement, not a reported candidate failure.

## Read the complete specification

- [Original conversation excerpts](conversation.md): the initial request, clarification, and corrections.
- [Rewritten Java code context](code_context.md): the existing entry and handler boundaries, with original code excluded.
- [Standardized English PRD](prd.md): configuration, per-placement rules, and the full behavior matrix.
- [17 weighted acceptance contracts](code_points.json): the source task's requirements and weights under public identifiers.

| PRD requirement | Code Points |
| :--- | :--- |
| R1: configuration | CP-01, CP-02 |
| R2: downstream request | CP-03 through CP-06 |
| R3: scopes and grant extensions | CP-07, CP-11 |
| R4: coexistence and result isolation | CP-08, CP-12 |
| R5: shared filtering | CP-09, CP-10 |
| R6: default adapter | CP-13, CP-14 |
| R7: landing adapter | CP-15 |
| R8: discovery first hop | CP-16 |
| R9: discovery second hop | CP-17 |

**Weights reflect verifiability and business importance, not code volume.** The PRD is translated and reorganized into English. Business labels are consistently renamed; technical fields and enum literals preserve their source spelling; original repository paths, internal links, operational configuration, source code, and patches are excluded. This requirement walkthrough does not assign a new candidate score.

## Code Point record format

Each `code_points` entry uses the actual `pace.models.CodePoint` serialization: `source`, `match_strategy`, `target_file`, `symbol_name`, `required_identifiers`, `criteria`, `allowed_alternatives`, `provenance`, and `weight`, alongside the descriptive fields. Titles and PRD-section links are presentation metadata under `provenance`.

The source's individual semantic criteria are translated separately rather than collapsed into one paragraph. Public criterion IDs are materialized before judging. Original file paths are omitted (`target_file` is empty and `location_redacted` is true); retained technical identifiers still provide retrieval hints. Source `point_source` becomes `source`, and the source routing label `symbol_check` is normalized to the runtime's `symbol_exists`. Presence of a name alone still does not earn behavioral credit.

## Machine-readable input

[`manifest.json`](manifest.json) connects the [initial mapping document](inputs/requirement_documents.json) and [selected conversation excerpts](inputs/conversation.json) to the approved PRD and contracts. The initial document deliberately excludes rules added by later clarification. Use `pace prepare` to read these inputs and inspect the source inventory and reconstruction prompt.

## Execute the method on this input

Use the [rewritten sandbox and exporter](sandbox/README.md) to exercise the complete pipeline with this real requirement bundle. The original task is Java; the portable adaptation is Python and is not original repository code or a benchmark result. Your own private settings supply the model service.
