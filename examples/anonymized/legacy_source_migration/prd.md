# Product Requirements Document: Legacy Benefit-Source Migration

## The task in one minute

Customers encounter benefits on campaign, landing, promotion, and discovery pages. Depending on the current state and configuration, the system prompts them to claim a benefit, grants one directly, or prompts them to use a benefit they already hold.

Replace the legacy benefit query paths with one unified service, including the additional-benefit path added by later clarification. Keep those customer-visible rules and the independent supplemental source working across all four entry points. For example, the campaign page prompts an unclaimed customer to claim the base benefit; after that benefit is claimed, it prompts use across both categories. A usable-only configuration additionally removes unavailable use candidates.

Here, **base** and **follow-up/additional** name the two benefit categories. **Claim**, **direct grant**, and **use** are distinct actions. These are public aliases for the original business concepts.

## 1. Purpose and background

An existing decision gateway combines benefit candidates from several sources and converts them into placement-specific responses. The original two legacy query families and the later-added queryNormalAddition path migrate to a unified benefit service without changing the established user-facing behavior. The independent queryRenderNew source remains active.

The change spans **four placements and four adapter roles**. Success requires preserving the behavior of the existing pipeline, including source coexistence, filtering, and result ordering. Adding an isolated service client does not complete the task.

## 2. Scope and terminology

| Role | Existing responsibility |
| :--- | :--- |
| Campaign placement | Claim prompts, usable benefits, and direct grants |
| Landing placement | State-dependent prompts and benefit display |
| Promotion placement | Follow-up direct grants |
| Discovery placement | First-hop aggregation and second-hop benefit selection |
| Decision entry | Reads configuration and queries enabled sources |
| Rendering and issuance service | Executes the unified benefit request |
| Default adapter | Converts common decision results |
| Landing adapter | Preserves landing-specific state mapping |
| Discovery first-hop adapter | Combines source contributions |
| Discovery second-hop adapter | Filters, deduplicates, and orders benefits |

Placement and component labels are **public role aliases**. Parameter names, enum values, and request literals retain their source spelling; PRD-mandated identifiers remain acceptance constraints. The existing rollout-cohort configuration is outside the requested change.

## 3. Configuration and request contract

### R1. Independent configuration

Introduce `queryNormalCc` as the independent source-enable flag and `queryNormalCcParams` as its separate four-field parameter carrier. Do not overload legacy flags or legacy parameter objects. Carry the following controls from decision configuration to execution:

| Control | Meaning |
| :--- | :--- |
| `urgeClaimType` | Which benefit category may produce a claim prompt |
| `directSendType` | Which benefit category is granted downstream |
| `urgeUseType` | Which benefit category may produce a use prompt |
| `onlyUrgeUseAvailable` | Whether use candidates must currently be usable |

### R2. Reachable downstream request

Connect `queryNormalCc` to the real `renderXfqDeliveryData` decision entry. Delegate to `renderNew` in the rendering and issuance service and retain its returned result as unified-source output. Set `ConsumeCouponRequest.bizType` to the fixed value `normal_cc`; do not derive it from incoming configuration.

Forward optional `activityId` into `ConsumeCouponRequest.activityId` to avoid a second activity decision downstream. A missing identifier does not block execution.

### R3. Scope values and grant extensions

| Scope | Included categories | Grant extensions |
| :--- | :--- | :--- |
| `base` | Base benefit | `compensateType = direct` |
| `addOrExtra` | Follow-up and additional benefits | `compensateSubType = directExtra` |
| `all` | Both categories | Both `compensateType` and `compensateSubType` |
| `none` | No selected condition | Neither extension |

The configuration interface cannot clear a selected dropdown. Therefore `none` must behave like an unselected condition. For shared postfilters, an unselected condition does not remove candidates. Direct grants are controlled by the downstream request, not by an additional postfilter.

The `extendParams` map must omit `scene`, `urgeClaimType`, `urgeUseType`, `returnAllSceneAdditionCoupons`, `directSendType`, and `onlyUrgeUseAvailable`. Configure those controls through the new parameter path rather than forwarding them as legacy extensions. The old `mktAction` and frontend-material option are outside the migration scope.

## 4. Execution and coexistence

### R4. Isolated results and selective replacement

The unified query and the migrated legacy queries are mutually exclusive. Queries for unrelated sources must continue. Store `renderNew` results in the dedicated `queryNormalCcResult` context field, not `renderModuleVO` (already used by another source): their response structure differs from legacy output and must not reuse another source's context field.

Multiple sources may contribute within one strategy execution. Unified results replace **only the migrated legacy contributions**. Preserve unrelated additions and avoid a global early return that discards them.

### R5. Shared filtering

Place reusable filtering in the shared adapter layer and invoke it on the actual unified conversion path. Apply claim scope, use scope, and the usable-only switch. A missing or `none` condition passes candidates through. When usable-only is enabled, remove unavailable use candidates.

## 5. Adapter compatibility

### R6. Default adapter

Recognize unified output and route it through `handleForQueryNormalCc`, a dedicated conversion method. Keep new and legacy conversions physically separate rather than placing all migration logic inside the old function. When unified data exists, suppress the migrated legacy additions while retaining other source contributions.

### R7. Landing adapter

Add a separate unified conversion path. Preserve existing landing-state mapping, apply shared filtering, and keep the legacy route available when the unified source is disabled.

### R8. Discovery first-hop adapter

Preserve unrelated source additions before selecting the unified or legacy conversion path. Avoid an early return that bypasses those additions.

### R9. Discovery second-hop adapter

Handle both benefit categories in the unified output. Preserve availability filtering, benefit-code filtering, deduplication by benefit code, and sorting. Retain a separate legacy conversion path.

## 6. Legacy-to-unified behavior matrix

This matrix is part of the acceptance contract. In particular, ordinary follow-up behavior from Legacy B maps to `all`, while additional-benefit behavior from the migrated `queryNormalAddition` source maps to `addOrExtra`. The independent `queryRenderNew` source is outside the migration.

| Placement / source | Existing behavior | Required unified behavior |
| :--- | :--- | :--- |
| Campaign / Legacy A | Smart prompt; base not claimed | Claim `base` |
| Campaign / Legacy A | Smart prompt; base already claimed | Use `all` |
| Campaign / Legacy A | Usable-only display | Enable usable-only filtering |
| Campaign / Legacy A | Direct grant | Grant `base` |
| Landing / Legacy A | Smart prompt | Same unclaimed/claimed branch as Campaign |
| Landing / Legacy A | Usable-only display | Enable usable-only filtering |
| Landing / Legacy A | Prompt use of all additional benefits | Use `all`, not `addOrExtra` |
| Promotion / Legacy B | Ordinary follow-up direct grant | Grant `all` |
| Discovery / Legacy B | Ordinary follow-up claim / grant | Claim / grant `all` |
| Discovery / `queryNormalAddition` | Supplemental claim | Claim `addOrExtra` |
| Discovery / `queryNormalAddition` | Supplemental grant | Grant `addOrExtra` |

## 7. Acceptance and open interface questions

The [17 Code Points](code_points.json) decompose R1–R9 into independently reviewable acceptance conditions. Their weights preserve the source task's weights. Declaration-only changes do not establish a working query or conversion path.

The source requirements leave exception fallback behavior unspecified. This example does not invent a retry or fallback policy. The existing rollout configuration is outside the requested implementation scope. Implementation choices must not silently become extra requirements.
