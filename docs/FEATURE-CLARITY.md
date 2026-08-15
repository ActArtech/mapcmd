# Feature clarity (adjacent GitHub)

Stars checked 2026-08-15. Steal packaging. Do not fork a category we already refused.

## Category winners

| Family | Exemplars | What they own | What they do not |
|--------|-----------|---------------|------------------|
| Architecture-as-code | LikeC4 (~5.4k), Structurizr | Text model, one command to preview, live views | Value, completeness, `next` |
| Software catalog | Backstage (~34k) | YAML inventory, owners, `dependsOn` | Prioritization. Install is weeks. |
| Strategy maps | OnlineWardleyMaps, awesome-wardley-maps | Value chain + evolution | Completeness % and a product `why` |
| Decision records | architecture-decision-record, MADR | Copyable *past* decision examples | A living map |
| Tech radar | ThoughtWorks build-your-own-radar, Zalando | Adopt/trial/hold lens | Dependency leverage |
| Prioritization CLIs | RICE / task CLIs (~0-2 stars) | A number on a list | Structure. Nobody clones these. |

## Public hole

None of the above ship **structure + value + incompleteness + next/why/impact** as a cold-runnable command. That is MapCmd v1.

## Packaging to copy

- **60-second cold command** (LikeC4: `npx likec4 start`) -> `python -m mapcmd next --map examples/atlas-compliance.map.yaml`
- **Text model in the repo** (LikeC4, Backstage YAML, Wardley maps-as-code)
- **Copyable case** (ADR repos) -> `docs/CASE_STUDY.md` plus Atlas YAML
- One visual or score story, labeled honest (radar lesson). No 3D globe.

## Do not build in this repo

- Diagram DSL / LikeC4 or Structurizr clone
- Backstage-class portal
- Wardley editor
- Agent OS / harness / named LLM loop runtime
- Paste-only brochure with fake CLI output
- Empty second repo `mapcmd-case-study`

## Track writeup

Longer notes: `launchpad/pads/publicstrat/tracks/mapcmd/GITHUB-LEARN-AND-APPLY.md` (workspace pad, not required to run this CLI).
