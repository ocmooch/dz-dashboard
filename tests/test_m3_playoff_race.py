"""M3 wiring: the playoff race on standings and seeds on the official bracket.

Plan ``docs/archive/sleeper-m3-playoff-race.md`` §3-§6. The engine's known answers are in
``tests/dashboard/test_playoff_race.py``; this file checks the route/fixture wiring.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from sqlalchemy.orm import Session

from ff_dashboard.analytics import standings as standings_mod
from ff_dashboard.analytics.brackets import seeds_match_bracket
from ff_dashboard.analytics.playoff_race import race_phase
from ff_dashboard.engine import create_readonly_engine
from tests.conftest import KNOWN
from tests.test_d5_brackets import _rows, _sid

if TYPE_CHECKING:
    from pathlib import Path

    from fastapi.testclient import TestClient

RACE_KEYS = (
    "playoff_field_size",
    "playoff_bye_count",
    "playoff_race_method",
    "playoff_race_phase",
    "playoff_scenarios",
)


def _standings(c: TestClient, sid: int, **params: int) -> dict:
    r = c.get(f"/v1/seasons/{sid}/standings", params=params)
    assert r.status_code == 200
    return r.json()["data"]


def test_in_progress_season_bounds_early(mixed_client: TestClient, mixed_era_db_path: Path) -> None:
    d = _standings(mixed_client, _sid(mixed_era_db_path))
    assert d["pending_week"] == 9 and d["regular_season_weeks"] == 14
    # Weeks 10-14 have no pairings yet → bounds; nobody decided, 6 weeks left → early.
    assert d["playoff_field_size"] == 6 and d["playoff_bye_count"] == 2
    assert d["playoff_race_method"] == "bounds"
    assert d["playoff_race_phase"] == "early"
    assert d["playoff_race_provisional"] is True
    assert d["playoff_scenarios"] is None
    seeds = [r["seed"] for r in d["rows"]]
    assert seeds == [1, 2, 3, 4, 5, 6, None, None, None, None, None, None]
    assert {r["playoff_status"] for r in d["rows"]} == {"alive"}
    for r in d["rows"]:  # bounds ranges: wide, never excluding the current seed
        lo, hi = r["seed_range"]
        assert lo <= (r["seed"] or 7) <= hi


def test_earlier_week_view_has_no_race(mixed_client: TestClient, mixed_era_db_path: Path) -> None:
    d = _standings(mixed_client, _sid(mixed_era_db_path), through_week=5)
    assert all(d[k] is None for k in RACE_KEYS)
    assert all(r["seed"] is None and r["playoff_status"] is None for r in d["rows"])


def test_legacy_season_all_null(client: TestClient) -> None:
    d = _standings(client, KNOWN["season_id"][2017])
    assert all(d[k] is None for k in RACE_KEYS)
    assert d["playoff_race_provisional"] is False
    assert all(
        r["seed"] is None and r["seed_range"] is None and r["playoff_status"] is None
        for r in d["rows"]
    )


def test_final_season(decided_client: TestClient, decided_db_path: Path) -> None:
    d = _standings(decided_client, _sid(decided_db_path))
    assert d["playoff_race_method"] == "final" and d["playoff_race_phase"] == "final"
    assert d["playoff_race_provisional"] is False and d["playoff_scenarios"] is None
    by_seed = sorted((r for r in d["rows"] if r["seed"]), key=lambda r: r["seed"])
    assert [r["playoff_status"] for r in by_seed] == ["clinched_bye"] * 2 + ["clinched"] * 4
    # Seeds follow wins then PF, independent of the post-playoff final_rank order.
    keys = [(-r["wins"], -r["points_for"]) for r in by_seed]
    assert keys == sorted(keys)
    assert sum(r["playoff_status"] == "eliminated" for r in d["rows"]) == 6


def test_decided_fixture_bracket_is_seeded_by_points_so_no_seeds(
    decided_client: TestClient, decided_db_path: Path
) -> None:
    """The decided fixture seeds its bracket by points over weeks 1-5 (not Sleeper's wins→PF),
    so standings seeds disagree with it, and the bracket honestly shows none."""
    sid = _sid(decided_db_path)
    made = {
        int(t)
        for (t,) in _rows(
            decided_db_path, "SELECT team_id FROM teams WHERE season_id=? AND made_playoffs=1", sid
        )
    }
    ours = {r["team_id"] for r in _standings(decided_client, sid)["rows"] if r["seed"]}
    assert made and made != ours  # fixture artifact, documented above
    b = decided_client.get(f"/v1/seasons/{sid}/bracket").json()["data"]
    official = b
    teams = [
        side
        for rnd in official["playoff_bracket"]["rounds"]
        for g in rnd["games"]
        for side in (g["team_a"], g["team_b"])
        if side
    ] + official["playoff_bracket"]["bye_teams"]
    assert teams and all(t["seed"] is None for t in teams)


def _br(rnd: int, a: int | None, b: int | None) -> SimpleNamespace:
    return SimpleNamespace(bracket="winners", round=rnd, team1_id=a, team2_id=b)


def test_seeds_match_bracket_six_team() -> None:
    # Sleeper's template: round 1 = 4v5, 6v3; round 2 = 1 v W(4v5), 2 v W(3v6).
    rows = [_br(1, 104, 105), _br(1, 106, 103), _br(2, 101, None), _br(2, 102, None)]
    seeds = {100 + i: i for i in range(1, 7)}
    assert seeds_match_bracket(rows, seeds, 6, 2)
    swapped = {**seeds, 103: 4, 104: 3}  # 3v5 / 6v4 pairs don't sum to 9
    assert not seeds_match_bracket(rows, swapped, 6, 2)
    wrong_bye = {**seeds, 102: 3, 103: 2}
    assert not seeds_match_bracket(rows, wrong_bye, 6, 2)


def test_seeds_match_bracket_four_and_eight() -> None:
    four = [_br(1, 1, 4), _br(1, 2, 3), _br(2, None, None)]
    assert seeds_match_bracket(four, {1: 1, 2: 2, 3: 3, 4: 4}, 4, 0)
    eight = [_br(1, i, 9 - i) for i in range(1, 5)]
    assert seeds_match_bracket(eight, {i: i for i in range(1, 9)}, 8, 0)
    assert not seeds_match_bracket(eight, {i: i for i in range(1, 8)}, 8, 0)


@pytest.mark.parametrize(
    ("method", "statuses", "left", "phase"),
    [
        ("final", ["clinched"], 0, "final"),
        ("bounds", ["alive", "alive"], 6, "early"),
        ("bounds", ["alive", "clinched"], 6, "open"),  # a lopsided race opens early
        ("bounds", ["alive", "eliminated"], 9, "open"),
        ("bounds", ["alive", "alive"], 2, "open"),  # a close race opens at ≤ 2 weeks
        ("exact", ["alive"], 1, "open"),
    ],
)
def test_race_phase(method: str, statuses: list[str], left: int, phase: str) -> None:
    assert race_phase(method, statuses, left) == phase


def test_last_week_pending_goes_exact_with_scenarios(
    mixed_era_db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the pending week as the last regular week, its pairings make the race exact, the
    gate opens, and scenarios carry plausibility from the season's own scores."""
    monkeypatch.setattr(standings_mod, "regular_season_weeks", lambda _s, _season: 9)
    eng = create_readonly_engine(f"sqlite:///{mixed_era_db_path}")
    try:
        with Session(eng) as s:
            d = standings_mod.compute_standings(
                s, _sid(mixed_era_db_path), race=True, scenarios=True
            )
    finally:
        eng.dispose()
    assert d is not None
    assert d["playoff_race_method"] == "exact"
    assert d["playoff_race_phase"] == "open"
    assert d["playoff_race_provisional"] is True
    assert all(r["seed_range"] is not None for r in d["rows"])
    sc = d["playoff_scenarios"]
    assert sc, "a week-9 race this tight has open goals"
    for e in sc:
        assert e["goal"] in ("bye", "berth")
        assert e["paths"] and all(p["plausibility"] is not None for p in e["paths"])
        assert all("_term" not in p for p in e["paths"])
    # A team with a scenario entry for a goal is not already decided on it.
    status = {r["team_id"]: r["playoff_status"] for r in d["rows"]}
    for e in sc:
        assert status[e["team_id"]] != "eliminated"
        if e["goal"] == "berth":
            assert status[e["team_id"]] == "alive"


def test_pre_generated_bracket_carries_standings_seeds(
    mixed_client: TestClient, mixed_era_db_path: Path
) -> None:
    """§0.2 cross-check: Sleeper's pre-generated bracket (current seeding) agrees with ours:
    round 1 = 4v5 and 6v3, seeds 1 and 2 on byes."""
    sid = _sid(mixed_era_db_path)
    seed = {r["team_id"]: r["seed"] for r in _standings(mixed_client, sid)["rows"]}
    b = mixed_client.get(f"/v1/seasons/{sid}/bracket").json()["data"]
    rnd1 = b["playoff_bracket"]["rounds"][0]["games"]
    pairs = sorted(sorted((g["team_a"]["seed"], g["team_b"]["seed"])) for g in rnd1)
    assert pairs == [[3, 6], [4, 5]]
    for g in rnd1:
        for side in (g["team_a"], g["team_b"]):
            assert side["seed"] == seed[side["team_id"]]
    byes = b["playoff_bracket"]["bye_teams"]
    assert sorted(t["seed"] for t in byes) == [1, 2]
    assert all(t["seed"] == seed[t["team_id"]] for t in byes)
    # The consolation side is unseeded.
    for rnd in b["consolation_bracket"]["rounds"]:
        for g in rnd["games"]:
            assert all(s is None or s["seed"] is None for s in (g["team_a"], g["team_b"]))


# --- legacy seeds read from the bracket (A2 / A3) ---------------------------------------------


def test_legacy_field_is_read_from_the_bracket(session: Session) -> None:
    # The fixture's 2015 postseason is a lone title game: a 2-team field, no byes, no config.
    from ff_dashboard.analytics.bracket import derived_winners_structure, season_bracket

    sid = KNOWN["season_id"][2015]
    d = derived_winners_structure(session, sid)
    assert d is not None and (d["field"], d["byes"]) == (2, 0)
    st = standings_mod.compute_standings(session, sid, race=True)
    assert st is not None and st["playoff_field_size"] == 2
    assert st["playoff_race_method"] == "final"
    seeds = {r["team_id"]: r["seed"] for r in st["rows"] if r["seed"] is not None}
    assert sorted(seeds.values()) == [1, 2]
    b = season_bracket(session, sid)
    assert b is not None
    refs = [
        g[s]
        for rnd in b["playoff_bracket"]["rounds"]
        for g in rnd["games"]
        for s in ("team_a", "team_b")
    ]
    assert {r["team_id"]: r["seed"] for r in refs if r} == seeds


def test_legacy_seeds_hidden_when_they_do_not_fit(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A bracket shape the wins→PF seeds can't reproduce (here: a bye they don't give) shows no seeds.
    from ff_dashboard.analytics import bracket as bracket_mod

    sid = KNOWN["season_id"][2015]
    st = standings_mod.compute_standings(session, sid, race=True)
    assert st is not None
    by_seed = {r["seed"]: r["team_id"] for r in st["rows"] if r["seed"] is not None}
    fake = {"field": 2, "byes": 1, "round1": [(by_seed[1], by_seed[2])], "bye_ids": set()}
    monkeypatch.setattr(bracket_mod, "derived_winners_structure", lambda _s, _sid: fake)
    st = standings_mod.compute_standings(session, sid, race=True)
    assert st is not None and st["playoff_field_size"] is None
    assert all(r["seed"] is None for r in st["rows"])
    b = bracket_mod.season_bracket(session, sid)
    assert b is not None
    refs = [
        g[s]
        for rnd in b["playoff_bracket"]["rounds"]
        for g in rnd["games"]
        for s in ("team_a", "team_b")
    ]
    assert all(r["seed"] is None for r in refs if r)


def test_bye_list_orders_by_seed_else_name() -> None:
    from ff_dashboard.analytics.bracket import _build_bracket_section

    def ref(tid: int, name: str, seed: int | None) -> dict[str, object]:
        return {"team_id": tid, "team_name": name, "seed": seed}

    def games(seeds: dict[int, int | None]) -> list[dict[str, object]]:
        names = {1: "Zed", 2: "Alpha", 3: "Mid", 4: "Bee", 5: "Cee", 6: "Dee"}
        r = {t: ref(t, names[t], seeds.get(t)) for t in names}
        return [
            {"week": 15, "team_a": r[3], "team_b": r[6], "winner_team_id": 3},
            {"week": 15, "team_a": r[4], "team_b": r[5], "winner_team_id": 4},
            {"week": 16, "team_a": r[1], "team_b": r[4], "winner_team_id": 1},
            {"week": 16, "team_a": r[2], "team_b": r[3], "winner_team_id": 2},
        ]

    seeded = _build_bracket_section(games({1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}), "playoff")
    assert [t["team_id"] for t in seeded["bye_teams"]] == [1, 2]
    unseeded = _build_bracket_section(games({}), "playoff")
    assert [t["team_name"] for t in unseeded["bye_teams"]] == ["Alpha", "Zed"]
