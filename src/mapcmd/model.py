from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

VALUE_LABELS = {
    "critical": 1.0,
    "high": 0.75,
    "medium": 0.5,
    "low": 0.25,
}


class MapError(ValueError):
    """Invalid map file or references."""


@dataclass
class Component:
    id: str
    name: str
    status: float
    value: str | float
    owner: str = ""
    description: str = ""
    type: str = ""
    fit: float | None = None
    effort: str = ""
    depends_on: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    links: list[str] = field(default_factory=list)
    evidence: str = ""

    @property
    def value_num(self) -> float:
        if isinstance(self.value, (int, float)):
            return float(self.value)
        key = str(self.value).strip().lower()
        if key not in VALUE_LABELS:
            raise MapError(f"component {self.id}: unknown value {self.value!r}")
        return VALUE_LABELS[key]

    @property
    def value_label(self) -> str:
        if isinstance(self.value, str):
            return self.value
        return f"{float(self.value):.2f}"


@dataclass
class Scoring:
    status_weight: float = 1.0
    value_weight: float = 1.0
    dependency_weight: float = 1.0


@dataclass
class ProductMap:
    path: Path
    id: str
    name: str
    version: str
    description: str
    scoring: Scoring
    components: list[Component]

    def by_id(self) -> dict[str, Component]:
        return {c.id: c for c in self.components}

    def dependents_of(self, component_id: str) -> list[Component]:
        return [c for c in self.components if component_id in c.depends_on]

    def upstream_of(self, component_id: str) -> list[Component]:
        index = self.by_id()
        node = index.get(component_id)
        if node is None:
            raise MapError(f"unknown component: {component_id}")
        missing = [dep for dep in node.depends_on if dep not in index]
        if missing:
            raise MapError(f"{component_id} depends_on missing ids: {missing}")
        return [index[dep] for dep in node.depends_on]


def _require(data: dict[str, Any], key: str, where: str) -> Any:
    if key not in data:
        raise MapError(f"{where}: missing {key}")
    return data[key]


def load_map(path: str | Path) -> ProductMap:
    file_path = Path(path)
    if not file_path.is_file():
        raise MapError(f"map not found: {file_path}")
    raw = yaml.safe_load(file_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise MapError("map root must be a mapping")

    meta = raw.get("meta") or {}
    if not isinstance(meta, dict):
        raise MapError("meta must be a mapping")
    scoring_raw = raw.get("scoring") or {}
    if not isinstance(scoring_raw, dict):
        raise MapError("scoring must be a mapping")
    components_raw = raw.get("components")
    if not isinstance(components_raw, list) or not components_raw:
        raise MapError("components must be a non-empty list")

    scoring = Scoring(
        status_weight=float(scoring_raw.get("status_weight", 1.0)),
        value_weight=float(scoring_raw.get("value_weight", 1.0)),
        dependency_weight=float(scoring_raw.get("dependency_weight", 1.0)),
    )

    components: list[Component] = []
    seen: set[str] = set()
    for i, item in enumerate(components_raw):
        if not isinstance(item, dict):
            raise MapError(f"components[{i}] must be a mapping")
        cid = str(_require(item, "id", f"components[{i}]"))
        if cid in seen:
            raise MapError(f"duplicate component id: {cid}")
        seen.add(cid)
        status = float(_require(item, "status", cid))
        if not 0.0 <= status <= 1.0:
            raise MapError(f"{cid}: status must be in [0, 1]")
        if cid in (item.get("depends_on") or []):
            raise MapError(f"{cid}: self-dependency")
        fit = item.get("fit")
        components.append(
            Component(
                id=cid,
                name=str(_require(item, "name", cid)),
                status=status,
                value=_require(item, "value", cid),
                owner=str(item.get("owner") or ""),
                description=str(item.get("description") or ""),
                type=str(item.get("type") or ""),
                fit=None if fit is None else float(fit),
                effort=str(item.get("effort") or ""),
                depends_on=[str(x) for x in (item.get("depends_on") or [])],
                tags=[str(x) for x in (item.get("tags") or [])],
                notes=str(item.get("notes") or ""),
                links=[str(x) for x in (item.get("links") or [])],
                evidence=str(item.get("evidence") or "").strip().lower(),
            )
        )

    product = ProductMap(
        path=file_path,
        id=str(_require(meta, "id", "meta")),
        name=str(_require(meta, "name", "meta")),
        version=str(meta.get("version") or ""),
        description=str(meta.get("description") or "").strip(),
        scoring=scoring,
        components=components,
    )
    validate_refs(product)
    return product


def validate_refs(product: ProductMap) -> list[str]:
    """Return warnings. Raises MapError on hard failures."""
    index = product.by_id()
    warnings: list[str] = []
    for comp in product.components:
        for dep in comp.depends_on:
            if dep not in index:
                raise MapError(f"{comp.id}: depends_on unknown id {dep!r}")
        if comp.value_label == "critical" and comp.status < 0.5:
            warnings.append(
                f"{comp.id}: critical value with status {comp.status:.2f} (gap)"
            )
        if comp.evidence not in ("known", "inferred"):
            warnings.append(
                f"{comp.id}: set evidence: known or inferred "
                "(status/value is otherwise unlabeled judgment)"
            )
    return warnings
