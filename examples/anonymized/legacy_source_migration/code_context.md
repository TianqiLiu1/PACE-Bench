# Simplified code environment

**The original task is a Java backend integration change. The snippets and directory layout below are rewritten illustrations, not original repository code, an accepted patch, or an agent output.** File and class names are public role aliases; the relevant interface fields and method names follow the real requirements.

## Existing components

```text
example-backend/                    # illustrative layout
  DecisionConfig.java              # which data sources to query
  DeliveryContext.java             # source-specific result storage
  DeliveryEntry.java               # renderXfqDeliveryData entry
  DefaultHandler.java              # common response conversion
  LandingHandler.java              # landing-state compatibility
  DiscoveryFirstHandler.java       # first-hop aggregation
  DiscoverySecondHandler.java      # filtering, deduplication, ordering
  BenefitClients.java              # interfaces to existing services
```

## Before the requested migration

The decision entry already queries the legacy migration targets (including the additional-benefit path) and the independent queryRenderNew source, then dispatches both to a placement-specific handler:

```java
// Rewritten Java-like fragment: dependencies and model details omitted.
DeliveryContext renderXfqDeliveryData(DecisionConfig config) {
    DeliveryContext context = new DeliveryContext();
    context.legacyResult = legacyClient.query(config);
    context.renderModuleVO = supplementalClient.queryRenderNew(config);
    return context;
}

List<Benefit> handleDeliveryAction(DeliveryContext context) {
    List<Benefit> output = new ArrayList<>();
    output.addAll(convertSupplemental(context.renderModuleVO));
    output.addAll(convertLegacy(context.legacyResult));
    return output;
}
```

`renderModuleVO` already belongs to the supplemental source. Reusing it for the new query could mix two result types. Returning immediately after new-source conversion could also bypass existing additions.

## What the agent must change

1. Carry the `queryNormalCc` switch and `queryNormalCcParams` into the real decision entry.
2. Call `renderNew` through the unified query and put its output in an independent `queryNormalCcResult` field.
3. Select the new or migrated-legacy conversion path while preserving supplemental contributions.
4. Apply the required claim/use filtering and retain the placement-specific compatibility rules.

The four behavior controls are `urgeClaimType`, `directSendType`, `urgeUseType`, and `onlyUrgeUseAvailable`. The optional `activityId` request binding is described separately in the [PRD](prd.md).

This context intentionally shows the **starting integration points**, rather than a completed solution. It is a reading aid, not a standalone executable Java project. The public Python evaluator is installed and run following the repository's [getting-started guide](../../../docs/GETTING_STARTED.md).

## Executable portable adaptation

The [sandbox](sandbox/README.md) provides a small rewritten Python adaptation of these integration roles. It exports real-case workflow inputs and runs without the original Java dependencies. It is explicitly separate from the original business repository and from the paper's model results.
