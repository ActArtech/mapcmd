# Case study: Atlas Compliance Platform (synthetic)

**Status:** invented company, invented map. No client data.  
**Map:** `examples/atlas-compliance.map.yaml`

## Context

Atlas sells SOC-style evidence collection: auth, document intake, policy engine, evidence collector, questionnaires, audit-pack export, client portal, notifications.

Sales demos the portal. Engineering is proud of notifications. Evidence collection is 25% complete. Policy rules are thin.

## Before

The team plans a portal IA rewrite and a notification center. Those surfaces look unfinished in screenshots. They are not what an auditor buys.

Typical next: polish the window.

## Intervention

Encode the system as a map. Each component has `status` (0-1), `value` (critical..low), and `depends_on`.

```text
python -m mapcmd next --map examples/atlas-compliance.map.yaml
python -m mapcmd impact evidence-collector --map examples/atlas-compliance.map.yaml
python -m mapcmd why policy-engine --map examples/atlas-compliance.map.yaml
```

`next` ranks **policy-engine**: critical value, 35% complete, three direct dependents (collector, questionnaire, export).  
Counter: **evidence-collector** is more incomplete (25%). A first draft of this case named the collector as next. The formula disagreed. Keep the formula.

## After

The shared next is **policy rules**, not the portal. Collector is the live counter (more incomplete, fewer direct dependents). Notifications stay low leverage. The portal remains a thin window later.

## Judgment (what we would change)

1. Do not let demo surfaces define the quarter.
2. Always print a counter. Rank-1 without a challenger is theater.
3. Keep the formula readable. If you cannot say the sentence "high value, incomplete, blocks A and B," the tool has failed.

## What this does not prove

- That a real customer map stays honest over time
- That an LLM loop beats this formula
- That Atlas is a real product (it is not)
