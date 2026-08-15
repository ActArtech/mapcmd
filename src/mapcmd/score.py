from __future__ import annotations

from dataclasses import dataclass

from mapcmd.model import Component, ProductMap


@dataclass
class Ranked:
    component: Component
    score: float
    dependents: list[Component]
    reasons: list[str]
    counters: list[str]


def leverage_score(product: ProductMap, component: Component) -> float:
    """value x incompleteness x (1 + dependents * dep weight)."""
    s = product.scoring
    need = 1.0 - component.status
    dependents = len(product.dependents_of(component.id))
    dep_boost = 1.0 + dependents * s.dependency_weight
    return component.value_num * s.value_weight * need * s.status_weight * dep_boost


def reasons_for(product: ProductMap, component: Component) -> list[str]:
    deps = product.dependents_of(component.id)
    lines = [
        f"{component.value_label} value with status {component.status:.0%}",
    ]
    if deps:
        names = ", ".join(d.id for d in deps)
        lines.append(f"{len(deps)} dependents blocked or weakened: {names}")
    else:
        lines.append("no dependents (lower structural leverage)")
    if component.notes:
        lines.append(component.notes)
    ev = component.evidence or "unlabeled"
    lines.append(f"evidence={ev} (status/value honesty)")
    return lines


def rank(product: ProductMap) -> list[Ranked]:
    ordered = sorted(
        product.components,
        key=lambda c: (-leverage_score(product, c), c.id),
    )
    ranked: list[Ranked] = []
    for i, comp in enumerate(ordered):
        counters: list[str] = []
        if i == 0 and len(ordered) > 1:
            alt = ordered[1]
            counters.append(
                f"{alt.id} is close: {alt.value_label} value, "
                f"status {alt.status:.0%}, score {leverage_score(product, alt):.2f}"
            )
            ids = {comp.id, alt.id}
            if "policy-engine" in ids and "evidence-collector" in ids:
                counters.append(
                    "without rules, evidence work may be misclassified"
                )
        ranked.append(
            Ranked(
                component=comp,
                score=leverage_score(product, comp),
                dependents=product.dependents_of(comp.id),
                reasons=reasons_for(product, comp),
                counters=counters,
            )
        )
    return ranked


def gaps(product: ProductMap, min_value: float = 0.75, max_status: float = 0.55) -> list[Ranked]:
    """High/critical value and still incomplete."""
    return [
        item
        for item in rank(product)
        if item.component.value_num >= min_value and item.component.status <= max_status
    ]
