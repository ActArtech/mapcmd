from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from mapcmd import __version__
from mapcmd.model import MapError, load_map, validate_refs
from mapcmd.score import choose_next, gaps, rank


def _default_map() -> Path:
    here = Path.cwd() / "map.yaml"
    if here.is_file():
        return here
    bundled = Path(__file__).resolve().parents[2] / "examples" / "atlas-compliance.map.yaml"
    return bundled


def _load(args: argparse.Namespace):
    path = Path(args.map) if args.map else _default_map()
    return load_map(path)


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        product = _load(args)
        warnings = validate_refs(product)
    except MapError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    payload = {
        "ok": True,
        "map_id": product.id,
        "components": len(product.components),
        "warnings": warnings,
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(f"OK  {product.id}  {len(product.components)} components")
        for w in warnings:
            print(f"WARN  {w}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    product = _load(args)
    statuses = [c.status for c in product.components]
    avg = sum(statuses) / len(statuses)
    critical_incomplete = [
        c for c in product.components if c.value_label == "critical" and c.status < 0.5
    ]
    top = rank(product)[0]
    payload = {
        "map_id": product.id,
        "name": product.name,
        "components": len(product.components),
        "avg_completeness": round(avg, 2),
        "critical_incomplete": [c.id for c in critical_incomplete],
        "top_gap": top.component.id,
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Map: {product.id}  ({product.name})")
    print(f"Components: {payload['components']}")
    print(f"Avg completeness: {payload['avg_completeness']:.2f}")
    print(
        "Critical incomplete: "
        + (", ".join(payload["critical_incomplete"]) or "none")
    )
    print(f"Top gap: {payload['top_gap']}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    product = _load(args)
    rows = [
        {
            "id": c.id,
            "name": c.name,
            "status": c.status,
            "value": c.value_label,
            "owner": c.owner,
        }
        for c in product.components
    ]
    if args.format == "json":
        print(json.dumps(rows, indent=2))
        return 0
    print(f"{'ID':<24} {'STATUS':>7} {'VALUE':<10} {'OWNER':<14} NAME")
    for row in rows:
        print(
            f"{row['id']:<24} {row['status']:>7.2f} {row['value']:<10} "
            f"{row['owner']:<14} {row['name']}"
        )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    product = _load(args)
    index = product.by_id()
    if args.id not in index:
        print(f"unknown component: {args.id}", file=sys.stderr)
        return 1
    c = index[args.id]
    payload = {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "status": c.status,
        "value": c.value_label,
        "owner": c.owner,
        "depends_on": c.depends_on,
        "dependents": [d.id for d in product.dependents_of(c.id)],
        "notes": c.notes,
        "tags": c.tags,
        "evidence": c.evidence or "unlabeled",
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    print(f"{c.name}  ({c.id})")
    if c.description:
        print(c.description)
    ev = c.evidence or "unlabeled"
    print(f"status={c.status:.2f}  value={c.value_label}  owner={c.owner}  evidence={ev}")
    print("depends_on: " + (", ".join(c.depends_on) or "(none)"))
    print("dependents: " + (", ".join(payload["dependents"]) or "(none)"))
    if c.notes:
        print(f"notes: {c.notes}")
    return 0


def _next_payload(product) -> dict[str, Any]:
    choice = choose_next(product)
    top = choice.recommendation
    raw = choice.raw_top
    gap = None
    if choice.gap is not None:
        g = choice.gap
        gap = {
            "id": g.component.id,
            "score": round(g.score, 3),
            "dependents": len(g.dependents),
            "type": g.component.type or "component",
            "reason": "blocks nothing or is an outcome; not a build next",
        }
    return {
        "map_id": product.id,
        "recommendation": {
            "id": top.component.id,
            "name": top.component.name,
            "rank": 1,
            "score": round(top.score, 3),
            "reasons": top.reasons,
            "counters": top.counters,
            "dependents": [d.id for d in top.dependents],
            "confidence": "medium-high",
        },
        "gap_not_next": gap,
        "raw_top_id": raw.component.id,
        "alternatives": [
            {"id": r.component.id, "score": round(r.score, 3)}
            for r in rank(product)
            if r.component.id != top.component.id
        ][:2],
    }


def cmd_next(args: argparse.Namespace) -> int:
    product = _load(args)
    payload = _next_payload(product)
    rec = payload["recommendation"]
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    gap = payload.get("gap_not_next")
    if gap:
        print(
            f"GAP (not next): {gap['id']}  score={gap['score']:.2f}  "
            f"blocks nothing or is an outcome"
        )
    print(f"NEXT: {rec['id']}")
    print(f"Score: {rec['score']:.2f}  (value x incompleteness x dependents)")
    print("Reasons:")
    for line in rec["reasons"]:
        print(f"  - {line}")
    print("Counters (challenge):")
    for line in rec["counters"] or ["(none)"]:
        print(f"  - {line}")
    if payload["alternatives"]:
        alt = ", ".join(a["id"] for a in payload["alternatives"])
        print(f"Also ranked: {alt}")
    print("Decision confidence (deterministic demo): medium-high")
    return 0


def cmd_gaps(args: argparse.Namespace) -> int:
    product = _load(args)
    items = gaps(product)
    payload = [
        {
            "id": i.component.id,
            "status": i.component.status,
            "value": i.component.value_label,
            "score": round(i.score, 3),
        }
        for i in items
    ]
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    if not payload:
        print("No high-value incomplete components.")
        return 0
    print("High-value incomplete:")
    for row in payload:
        print(
            f"  {row['id']:<24} value={row['value']:<10} "
            f"status={row['status']:.2f}  score={row['score']:.2f}"
        )
    return 0


def cmd_impact(args: argparse.Namespace) -> int:
    product = _load(args)
    index = product.by_id()
    if args.id not in index:
        print(f"unknown component: {args.id}", file=sys.stderr)
        return 1
    up = [c.id for c in product.upstream_of(args.id)]
    down = [c.id for c in product.dependents_of(args.id)]
    payload = {
        "id": args.id,
        "upstream": up,
        "downstream": down,
        "blockers_if_weak": down,
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Component: {args.id}")
    print("Upstream (depends_on): " + (", ".join(up) or "(none)"))
    print("Downstream (dependents): " + (", ".join(down) or "(none)"))
    if down:
        print("Blockers if weak: " + ", ".join(down))
    return 0


def cmd_why(args: argparse.Namespace) -> int:
    product = _load(args)
    index = product.by_id()
    if args.id not in index:
        print(f"unknown component: {args.id}", file=sys.stderr)
        return 1
    ranked = rank(product)
    item = next(r for r in ranked if r.component.id == args.id)
    place = next(i for i, r in enumerate(ranked, start=1) if r.component.id == args.id)
    payload = {
        "id": args.id,
        "rank": place,
        "score": round(item.score, 3),
        "reasons": item.reasons,
        "formula": "value_num * value_weight * (1 - status) * status_weight * (1 + dependents * dependency_weight)",
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    print(
        f"{args.id} ranks #{place} because it is {item.component.value_label} value, "
        f"{item.component.status:.0%} complete, and has {len(item.dependents)} dependents."
    )
    for line in item.reasons:
        print(f"  - {line}")
    print(f"Score {item.score:.2f}  formula: {payload['formula']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--map",
        default=argparse.SUPPRESS,
        help="Path to *.map.yaml (default: ./map.yaml or bundled Atlas)",
    )
    shared.add_argument(
        "--format",
        choices=("text", "json"),
        default=argparse.SUPPRESS,
        help="Human table or agent JSON",
    )
    parser = argparse.ArgumentParser(
        prog="mapcmd",
        description="Structural + value map. Decide what to build next, with reasons.",
    )
    parser.add_argument("--map", help="Path to *.map.yaml (default: ./map.yaml or bundled Atlas)")
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Human table or agent JSON",
    )
    parser.add_argument("--version", action="version", version=f"mapcmd {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        return sub.add_parser(name, help=help_text, parents=[shared])

    add("validate", "Check ids, deps, status range").set_defaults(func=cmd_validate)
    add("status", "Overview: counts, avg completeness, top gap").set_defaults(func=cmd_status)
    add("list", "List components").set_defaults(func=cmd_list)
    p_show = add("show", "One component + deps")
    p_show.add_argument("id")
    p_show.set_defaults(func=cmd_show)
    add("next", "Recommend what to work on next").set_defaults(func=cmd_next)
    add("gaps", "High-value incomplete parts").set_defaults(func=cmd_gaps)
    p_imp = add("impact", "Upstream / downstream")
    p_imp.add_argument("id")
    p_imp.set_defaults(func=cmd_impact)
    p_why = add("why", "Explain rank for one component")
    p_why.add_argument("id")
    p_why.set_defaults(func=cmd_why)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except MapError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
