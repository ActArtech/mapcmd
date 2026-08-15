# Authoring a MapCmd map

A map is only as honest as `status` and `value`. The CLI will rank fiction confidently if you type fiction.

## Required fields

| Field | Meaning |
|-------|---------|
| `id` | Stable slug |
| `name` | Human label |
| `status` | Completeness 0-1. Be conservative. |
| `value` | `critical` / `high` / `medium` / `low` |
| `depends_on` | Direct deps only (not the whole downstream chain) |
| `evidence` | `known` or `inferred` |

`validate` warns if `evidence` is missing. `next` / `why` print the label so a rank-1 on inferred numbers is visible.

## known vs inferred

- **known:** measured or observed (shipped in prod, ticket counts, you used it this week)
- **inferred:** from docs, memory, or a walkthrough. Fine for a first map. Do not treat `next` as telemetry.

## Honesty rules

1. Do not copy Atlas and rename the company.
2. Prefer fewer true components over a complete-looking guess.
3. `depends_on` is **direct** only. Transitive dependents are not scored.
4. If a lane exists in the product UI but not in the legal system, that mismatch is a component (or a note on both sides).
5. Keep real maps out of `examples/` and out of the public GitHub tree. Use `maps/private/`.
6. **Outcomes are not `next`.** A P0 like "unaided owner path" is `type: outcome` (or `goal` / `bet`). It may show as **GAP (not next)**. `next` is a **blocker** that other nodes depend on.
7. Do not mark the slogan critical+empty and expect leverage. Do not add fake `depends_on` to make a goal look structural.

## Run

```text
python -m mapcmd validate --map maps/private/your.map.yaml
python -m mapcmd next --map maps/private/your.map.yaml
python -m mapcmd gaps --map maps/private/your.map.yaml
```

If rank-1 is obvious, embarrassing, or driven only by inferred fields, fix the map before changing the formula.
