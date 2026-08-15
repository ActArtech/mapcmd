from pathlib import Path

from mapcmd.cli import main
from mapcmd.model import load_map
from mapcmd.score import choose_next, gaps, rank

ATLAS = Path(__file__).resolve().parents[1] / "examples" / "atlas-compliance.map.yaml"


def test_atlas_next_is_policy_engine():
    product = load_map(ATLAS)
    top = rank(product)[0]
    second = rank(product)[1]
    assert top.component.id == "policy-engine"
    assert second.component.id == "evidence-collector"
    assert any("evidence-collector" in c for c in top.counters)


def test_atlas_gaps_include_collector_and_policy():
    product = load_map(ATLAS)
    ids = {g.component.id for g in gaps(product)}
    assert "evidence-collector" in ids
    assert "policy-engine" in ids
    assert "notifications" not in ids


def test_atlas_impact_collector():
    product = load_map(ATLAS)
    down = {c.id for c in product.dependents_of("evidence-collector")}
    assert down == {"questionnaire-runner", "audit-pack-export"}


def test_cli_next_json_matches_rank(capsys):
    import json

    product = load_map(ATLAS)
    expected = choose_next(product).recommendation.component.id
    code = main(["--map", str(ATLAS), "--format", "json", "next"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    rec = payload["recommendation"]
    assert rec["id"] == expected
    assert rec["reasons"]
    assert rec["counters"]
    assert any(rank(product)[1].component.id in c for c in rec["counters"])


def test_cli_gaps_uses_score_gaps(capsys):
    import json

    product = load_map(ATLAS)
    expected = {g.component.id for g in gaps(product)}
    code = main(["--map", str(ATLAS), "--format", "json", "gaps"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert {row["id"] for row in payload} == expected
    assert "notifications" not in expected


def test_cli_impact_direct_dependents_only(capsys):
    import json

    product = load_map(ATLAS)
    expected = {c.id for c in product.dependents_of("evidence-collector")}
    code = main(
        ["--map", str(ATLAS), "--format", "json", "impact", "evidence-collector"]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert set(payload["downstream"]) == expected
    assert "client-portal" not in payload["downstream"]


def test_cli_validate_ok():
    assert main(["--map", str(ATLAS), "validate"]) == 0


def test_case_study_matches_engine_rank():
    case = (ATLAS.parents[1] / "docs" / "CASE_STUDY.md").read_text(encoding="utf-8")
    product = load_map(ATLAS)
    top = rank(product)[0].component.id
    assert f"`next` ranks **{top}**" in case
    assert "client data" in case.lower() or "invented" in case.lower()
