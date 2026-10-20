# Selected original conversation excerpts

**Construction source: matched migration document + initial user request + later user clarifications.** The final PRD consolidates those sources. During benchmark execution, the coding agent receives the final PRD and base repository; it does not receive the construction conversation or Code Points.

These are selected English translations of the original user–agent conversation for this real task. Internal repository names, component names, paths, and document links are replaced or omitted. Technical field and method names needed to understand the requirement are retained. Ellipses mark omissions; the sequence below follows the source conversation.

## 1. The initial migration request

**User — translated excerpt**

> Our benefit system is migrating from the legacy service to the new service. The existing delivery path still queries the legacy service for base benefits. Move that logic to `renderNew`. The delivery entry is `renderXfqDeliveryData`. Read the code and background, then clarify the requirements first.

The user also supplied a migration behavior table. Its internal path is omitted here.

**Assistant — translated excerpt**

> I will first read the migration table to consolidate the original requirements.

## 2. Compatibility requires more than adding a query

**User — translated excerpt**

> Besides adding `queryNormalCc` in `renderXfqDeliveryData`, `actionHandler.handleDeliveryAction(actionContext)` also needs to change. Different sources return different data structures. Keep new-source conversion separate from legacy conversion, in different methods within the same class. Confirm your understanding before continuing the technical design.

**User — translated excerpt, later clarification**

> `renderModuleVO` is already used by `queryRenderNew`. You need a new field.

**Assistant — translated excerpt**

> The `queryNormalCc` result needs its own context field, such as `queryNormalCcResult`; it cannot reuse `renderModuleVO`. New and legacy conversions must also be separated into different methods.

**Final contract:** separate result storage and separate conversion paths → CP-12 and CP-13.

## 3. Request fields must follow the business contract

**User — translated excerpts from successive clarifications**

> `queryNormalCcParams` has only four parameters. Your design describes it incorrectly.

> `bizType` should be fixed to `normal_cc`; it cannot come from `actionDecideConfig.getBizType()`.

> Add optional `activityId` to `queryNormalCc`, write it into `ConsumeCouponRequest.activityId`, and avoid another activity decision inside `renderNew`.

**Final contract:** four behavior controls plus the optional request binding → CP-02, CP-05, and CP-06. The final [PRD](prd.md) lists exact field names and compensation rules.

## 4. Replace the migrated sources, preserve the others

**User — translated excerpts**

> A strategy can query multiple sources and therefore has multiple conversion paths. If you return early to convert one result, will the other source results be ignored?

> When new-source data exists, discard the old-source data.

> Will that early return also discard data from other sources?

**Assistant — translated excerpt**

> `renderModuleVO` from `queryRenderNew` is an independent source outside this migration. Only the migration targets should be replaced; `renderModuleVO` must always be retained.

**Final contract:** migrated results are replaced selectively; unrelated additions survive → CP-08 and CP-14.

## From the conversation to acceptance

The [standardized PRD](prd.md) consolidates the supported final scope. The [Code Points](code_points.json) record the acceptance conditions, source classification, permitted alternatives, retrieval metadata, and weights. The [rewritten code context](code_context.md) shows the pre-change shape of the system without distributing original business code.
