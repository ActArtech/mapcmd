import json
from pathlib import Path

from mapcmd.cli import main
from mapcmd.model import load_map
from mapcmd.score import choose_next, gaps, has_dependents, rank

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "next-split.map.yaml"
ATLAS = Path(__file__).resolve().parents[1] / "examples" / "atlas-compliance.map.yaml"


def test_raw_score_prefers_zero_dep_hole():
    product = load_map(FIXTURE)
    raw = rank(product)[0].component
    assert not has_dependents(product, raw)
    assert raw.id != choose_next(product).recommendation.component.id


def test_choose_next_picks_blocker_with_dependents():
    product = load_map(FIXTURE)
    choice = choose_next(product)
    rec = choice.recommendation.component
    assert has_dependents(product, rec)
    assert rec.id != rank(product)[0].component.id
    assert choice.gap is not None
    assert not has_dependents(product, choice.gap.component)


def test_cli_next_split_text_and_json(capsys):
    product = load_map(FIXTURE)
    choice = choose_next(product)
    next_id = choice.recommendation.component.id
    hole_id = choice.raw_top.component.id

    code = main(["--map", str(FIXTURE), "--format", "json", "next"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["recommendation"]["id"] == next_id
    assert payload["recommendation"]["dependents"]
    assert payload["gap_not_next"]["id"] == hole_id
    assert payload["raw_top_id"] == hole_id

    code = main(["--map", str(FIXTURE), "next"])
    assert code == 0
    text = capsys.readouterr().out
    assert f"NEXT: {next_id}" in text
    assert f"GAP (not next): {hole_id}" in text


def test_gaps_includes_raw_hole_via_cli(capsys):
    product = load_map(FIXTURE)
    hole = rank(product)[0].component.id
    gap_ids = {g.component.id for g in gaps(product)}
    assert hole in gap_ids
    code = main(["--map", str(FIXTURE), "--format", "json", "gaps"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert hole in {row["id"] for row in payload}


def test_atlas_next_still_has_dependents(capsys):
    product = load_map(ATLAS)
    rec = choose_next(product).recommendation
    assert rec.dependents
    assert rec.component.id == rank(product)[0].component.id
    code = main(["--map", str(ATLAS), "--format", "json", "next"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["recommendation"]["id"] == rec.component.id
    assert payload["recommendation"]["dependents"]
    assert payload.get("gap_not_next") is None
