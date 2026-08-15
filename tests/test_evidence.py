import json
from pathlib import Path

from mapcmd.cli import main
from mapcmd.model import load_map, validate_refs
from mapcmd.score import rank

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "evidence-labeled.map.yaml"


def test_validate_warns_unlabeled_evidence_via_cli(capsys):
    code = main(["--map", str(FIXTURE), "--format", "json", "validate"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    warnings = payload["warnings"]
    assert any("unlabeled" in w and "evidence" in w for w in warnings)
    assert not any(w.startswith("core:") and "evidence" in w for w in warnings)
    assert not any(w.startswith("gap:") and "set evidence" in w for w in warnings)


def test_next_prints_evidence_label_from_loaded_map(capsys):
    product = load_map(FIXTURE)
    expected = rank(product)[0].component.id
    code = main(["--map", str(FIXTURE), "--format", "json", "next"])
    assert code == 0
    rec = json.loads(capsys.readouterr().out)["recommendation"]
    assert rec["id"] == expected
    assert any("evidence=" in line for line in rec["reasons"])
    top = product.by_id()[expected]
    assert f"evidence={top.evidence or 'unlabeled'}" in " ".join(rec["reasons"])


def test_load_map_keeps_evidence_field():
    product = load_map(FIXTURE)
    assert product.by_id()["gap"].evidence == "inferred"
    assert product.by_id()["core"].evidence == "known"
    warns = validate_refs(product)
    assert any("unlabeled" in w for w in warns)
