# Agents

This repo is a **deterministic map CLI**, not a planning agent.

1. Read the YAML. Do not invent components.
2. Prefer `mapcmd next --format json` and `mapcmd impact <id> --format json`.
3. Do not skip the counter-argument on `next`.
4. Do not add a harness, LLM loop, or schema platform here.
5. After `next`, stop unless the human picks a component to implement.
