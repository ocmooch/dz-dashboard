"""Known answers for ``analytics/playoff_race.py`` (plan ``sleeper-m3-playoff-race.md`` §2, §6)."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from ff_dashboard.analytics.playoff_race import (
    RaceTeam,
    bye_count,
    current_seeds,
    playoff_race,
    playoff_scenarios,
    score_distribution,
    strip_terms,
    term_holds,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sleeper_scenarios_2026w14.json"


def _t(tid: int, w: int, losses: int, pf: float, left: int = 1, ties: int = 0) -> RaceTeam:
    return RaceTeam(tid, w, losses, ties, pf, left)


def _status(race: dict, tid: int) -> str:
    return race["teams"][tid]["playoff_status"]


@pytest.fixture(scope="module")
def sleeper() -> dict:
    fx = json.loads(FIXTURE.read_text())
    teams = [
        _t(r["team_id"], r["wins"], r["losses"], r["points_for"])
        for r in fx["standings_through_week_13"]
    ]
    remaining = [tuple(p) for p in fx["pairings_pending_week"]]
    return {"fx": fx, "teams": teams, "remaining": remaining}


# --- 10: byes ---------------------------------------------------------------------------------


@pytest.mark.parametrize(("field", "byes"), [(6, 2), (4, 0), (5, 3), (8, 0), (7, 1), (1, 0)])
def test_bye_count(field: int, byes: int) -> None:
    assert bye_count(field) == byes


# --- 1: the live 2026 week-14 shape -----------------------------------------------------------


def test_live_2026_shape(sleeper: dict) -> None:
    race = playoff_race(sleeper["teams"], sleeper["remaining"], 6)
    assert race is not None and race["method"] == "exact" and race["bye_count"] == 2
    t = race["teams"]
    assert t[202] == {"seed": 1, "seed_range": [1, 1], "playoff_status": "clinched_bye"}
    assert t[194] == {"seed": 2, "seed_range": [2, 6], "playoff_status": "clinched"}
    for tid in (195, 197, 199, 200):
        assert t[tid]["playoff_status"] == "clinched"
        assert t[tid]["seed_range"] == [2, 6]
    assert [t[x]["seed"] for x in (195, 197, 199, 200)] == [3, 4, 5, 6]
    for tid in (201, 204, 193, 198, 203, 196):
        assert t[tid] == {"seed": None, "seed_range": [7, 7], "playoff_status": "eliminated"}


# --- 2: head-to-head coupling; bounds never contradicts exact ---------------------------------


def test_head_to_head_coupling_exact_vs_bounds() -> None:
    # Leader 5-0; chasers 3-2 play each other; a 1-4 team plays the leader. Field 2.
    # Exact: only one chaser can reach 4-2, so at most one team catches... the leader stays
    # top-2 in every outcome. Bounds lets both chasers reach 4-2 and tie it.
    teams = [_t(1, 4, 1, 500), _t(2, 3, 2, 600), _t(3, 3, 2, 590), _t(4, 1, 4, 400)]
    remaining = [(2, 3), (1, 4)]
    exact = playoff_race(teams, remaining, 2)
    bounds = playoff_race(teams, None, 2)
    assert exact is not None and bounds is not None
    assert _status(exact, 1) == "clinched"
    assert _status(bounds, 1) == "alive"
    for tid in (1, 2, 3, 4):
        b, e = _status(bounds, tid), _status(exact, tid)
        assert b == "alive" or b == e or (b == "clinched" and e == "clinched_bye")


# --- 3 / 4: win-pct ties ------------------------------------------------------------------------


def test_tie_no_games_left_pf_decides() -> None:
    teams = [_t(1, 5, 1, 700, 0), _t(2, 4, 2, 650, 0), _t(3, 4, 2, 600, 0), _t(4, 1, 5, 500, 0)]
    # Everyone done except nothing — use one live game elsewhere to stay out of "final".
    teams.append(_t(5, 0, 5, 400, 1))
    teams.append(_t(6, 0, 5, 380, 1))
    race = playoff_race(teams, [(5, 6)], 2)
    assert race is not None and race["method"] == "exact"
    assert _status(race, 2) == "clinched"  # PF 650 > 600 is fixed
    assert _status(race, 3) == "eliminated"


def test_tie_with_game_left_never_clinched_on_pf() -> None:
    # 2 and 3 can finish level; their PF order isn't known until they've played.
    teams = [_t(1, 6, 0, 700), _t(2, 4, 2, 900), _t(3, 3, 3, 500), _t(4, 0, 6, 400)]
    race = playoff_race(teams, [(1, 2), (3, 4)], 2)
    assert race is not None
    assert _status(race, 2) == "alive"
    assert _status(race, 3) == "alive"


# --- 5: a tied game matters ---------------------------------------------------------------------


def test_tied_game_outcome_is_enumerated() -> None:
    # Field 1. Team 1 (5-1, PF 600) plays team 2 (4-2, PF 900); 2 wins → 5-2 v 5-2, PF unknown.
    # A loss by 1 alone isn't the only threat: with a tie, 1 is 5.5 v 2's 4.5 → still ahead.
    # Status must be alive (not clinched), and with ties enumerated 2 is never eliminated.
    teams = [_t(1, 5, 1, 600), _t(2, 4, 2, 900), _t(3, 0, 6, 1), _t(4, 0, 6, 2)]
    race = playoff_race(teams, [(1, 2), (3, 4)], 1)
    assert race is not None
    assert _status(race, 1) == "alive"
    assert _status(race, 2) == "alive"
    # Field 2 with 3 at 4-1-1: ties are the only way 3 stays level with 2.
    teams = [_t(1, 6, 0, 600), _t(2, 4, 2, 500), _t(3, 4, 1, 400, ties=1), _t(4, 0, 6, 1)]
    race = playoff_race(teams, [(2, 3), (1, 4)], 2)
    assert race is not None
    # 3 beats 2 → 5-1-1 v 4-3; tie → 4-1-2 v 4-2-1 (3 ahead); 2 wins → 5-2 v 4-2-1: 2 ahead.
    assert _status(race, 3) == "alive"
    # Without the tie outcome team 2 would look "never eliminated by ties"; with it, the
    # only path for 2 is a win — so 2 is alive, not clinched.
    assert _status(race, 2) == "alive"


def test_tied_game_breaks_a_false_clinch() -> None:
    # Team 1: 4-2 PF 100, plays team 2: 4-2 PF 100. Team 3: 4-2-0 PF 200, plays 4.
    # Field 2. Without ties, one of 1/2 reaches 5-2 and 3 needs a win... a tie leaves
    # 1 and 2 at 4-2-1 (pct .643) behind 3 at 5-2 (.714) and level with each other.
    teams = [_t(1, 4, 2, 100), _t(2, 4, 2, 100), _t(3, 4, 2, 200), _t(4, 0, 6, 1)]
    race_ties = playoff_race(teams, [(1, 2), (3, 4)], 2)
    assert race_ties is not None
    # 3 wins → 5-2; 1-2 decided → winner 5-2 top 2 for sure. 1-2 tied → both 4-2-1: second
    # place is a PF tie, so neither is clinched; with a 3 loss everyone is level.
    assert _status(race_ties, 1) == "alive"
    assert _status(race_ties, 3) == "alive"


# --- 6 / 7: bounds fallbacks --------------------------------------------------------------------


def test_unknown_pairings_use_bounds() -> None:
    teams = [_t(1, 10, 0, 1000, 2), _t(2, 5, 5, 900, 2), _t(3, 4, 6, 800, 2), _t(4, 0, 10, 1, 2)]
    race = playoff_race(teams, None, 2)
    assert race is not None and race["method"] == "bounds"
    # Bounds ranges are sound: 10-0 stays top (the best chaser ends 7-5); 0-10 stays out.
    assert race["teams"][1]["seed_range"] == [1, 1]
    assert race["teams"][4]["seed_range"] == [3, 3]  # field + 1 = out
    assert _status(race, 1) == "clinched"
    assert _status(race, 4) == "eliminated"


def test_more_games_than_exact_limit_use_bounds() -> None:
    teams = [_t(i, 3, 3, 100.0 * i, 2) for i in range(1, 5)]
    remaining = [(1, 2), (3, 4), (1, 3), (2, 4)]
    assert playoff_race(teams, remaining, 2)["method"] == "exact"  # type: ignore[index]
    assert playoff_race(teams, remaining, 2, exact_limit=3)["method"] == "bounds"  # type: ignore[index]


def test_pairings_not_matching_games_left_use_bounds() -> None:
    teams = [_t(1, 3, 3, 100), _t(2, 3, 3, 200), _t(3, 3, 3, 300), _t(4, 3, 3, 400)]
    race = playoff_race(teams, [(1, 2)], 2)  # 3 and 4 also have a game left
    assert race is not None and race["method"] == "bounds"


# --- 8: final -----------------------------------------------------------------------------------


def test_final_season() -> None:
    teams = [_t(i, 14 - i, i, 1000.0 - i, 0) for i in range(1, 13)]
    race = playoff_race(teams, [], 6)
    assert race is not None and race["method"] == "final"
    seeds = {tid: v["seed"] for tid, v in race["teams"].items()}
    assert seeds == {i: (i if i <= 6 else None) for i in range(1, 13)}
    assert [_status(race, i) for i in (1, 2, 3, 6, 7)] == [
        "clinched_bye",
        "clinched_bye",
        "clinched",
        "clinched",
        "eliminated",
    ]


# --- 9: gaps --------------------------------------------------------------------------------------


@pytest.mark.parametrize("field", [None, 0, 4, 5])
def test_gap_field_size(field: int | None) -> None:
    teams = [_t(i, 3, 3, 100.0 * i) for i in range(1, 5)]
    assert playoff_race(teams, [(1, 2), (3, 4)], field) is None
    assert playoff_scenarios(teams, [(1, 2), (3, 4)], field) is None


def test_current_seeds_order_wins_then_pf() -> None:
    teams = [_t(1, 3, 3, 500), _t(2, 4, 2, 100), _t(3, 3, 3, 600), _t(4, 0, 6, 900)]
    assert current_seeds(teams, 2) == {2: 1, 3: 2, 1: None, 4: None}


def test_score_distribution() -> None:
    assert score_distribution([100.0, 120.0]) is None
    mu, sd = score_distribution([100.0, 110.0, 120.0, 130.0])  # type: ignore[misc]
    assert mu == 115.0 and sd == pytest.approx(12.91, abs=0.01)


# --- §2.1 scenarios: synthetic ------------------------------------------------------------------


def _entry(entries: list[dict] | None, tid: int, goal: str) -> dict | None:
    return next((e for e in entries or [] if e["team_id"] == tid and e["goal"] == goal), None)


def _flat(entry: dict) -> list[list[tuple]]:
    """Each path as sorted (kind, team, result/other) tuples, shared conditions included."""

    def key(c: dict) -> tuple:
        return (c["kind"], c["team_id"], c.get("result") or c.get("other_id"))

    shared = [key(c) for c in entry["shared"]]
    return [sorted(shared + [key(c) for c in p["conditions"]]) for p in entry["paths"]]


def test_scenario_single_condition() -> None:
    # Field 1, no byes. 1 (5-1) v 2 (4-2, more PF); 3/4 out of it. 1 is in with a win.
    teams = [_t(1, 5, 1, 500), _t(2, 4, 2, 900), _t(3, 0, 6, 1), _t(4, 0, 6, 2)]
    sc = playoff_scenarios(teams, [(1, 2), (3, 4)], 1)
    e1 = _entry(sc, 1, "berth")
    assert e1 is not None
    assert _flat(e1) == [[("result", 1, "win")]]
    # 2 needs the win and to finish ahead on PF: implied by winning (900 > 500) → just "win".
    assert _flat(_entry(sc, 2, "berth")) == [[("result", 2, "win")]]  # type: ignore[arg-type]


def test_scenario_or_of_two() -> None:
    # Field 2. 1 is 5-0 (in). 2 and 3 are 3-2 and play the cellar. 2 gets in by finishing
    # ahead of 3: a win + a 3 loss, or staying ahead on PF whenever they finish level.
    teams = [
        _t(1, 5, 0, 900, 1),
        _t(2, 3, 2, 600, 1),
        _t(3, 3, 2, 500, 1),
        _t(4, 0, 5, 1, 1),
        _t(5, 0, 5, 2, 1),
        _t(6, 0, 5, 3, 1),
    ]
    sc = playoff_scenarios(teams, [(2, 4), (3, 5), (1, 6)], 2)
    e2 = _entry(sc, 2, "berth")
    assert e2 is not None
    flat = _flat(e2)
    assert sorted(flat) == [
        [("result", 2, "win"), ("result", 3, "loss")],
        [("result", 2, "win"), ("stay_ahead", 2, 3)],
        [("result", 3, "loss"), ("stay_ahead", 2, 3)],
    ]


def test_scenario_outscore_margin() -> None:
    # Field 1. 1 (4-1, PF 500) and 2 (4-1, PF 520) play others. 1 must win and outscore 2 by
    # more than 20 when both win: "outscore by 20.01".
    teams = [_t(1, 4, 1, 500), _t(2, 4, 1, 520), _t(3, 0, 5, 1), _t(4, 0, 5, 2)]
    sc = playoff_scenarios(teams, [(1, 3), (2, 4)], 1)
    e1 = _entry(sc, 1, "berth")
    assert e1 is not None
    outs = [
        c for p in e1["paths"] for c in p["conditions"] + e1["shared"] if c["kind"] == "outscore"
    ]
    assert outs and all(c["other_id"] == 2 and c["by"] == 20.01 for c in outs)


def test_scenario_no_entry_for_decided_goal(sleeper: dict) -> None:
    sc = playoff_scenarios(sleeper["teams"], sleeper["remaining"], 6, score_dist=(122.75, 29.63))
    assert sc is not None
    assert {e["goal"] for e in sc} == {"bye"}  # the field is decided: no berth cards
    assert {e["team_id"] for e in sc} == {194, 195, 197, 199, 200}  # 202's bye is clinched
    serial = strip_terms(sc)
    assert serial is not None and all("_term" not in p for e in serial for p in e["paths"])


def test_scenarios_need_exact(sleeper: dict) -> None:
    assert playoff_scenarios(sleeper["teams"], None, 6) is None


# --- §6 the Sleeper oracle -----------------------------------------------------------------------


def _sleeper_cond(c: dict, me: int, st: dict, wk: dict, res: dict) -> bool:
    t = me if c.get("team_id") == "self" else c.get("team_id")
    if "result" in c:
        return res[t] == c["result"]
    if "stay_ahead" in c:
        o = c["stay_ahead"]
        return st[me] + wk[me] > st[o] + wk[o]
    o = c["outscore"]
    return wk[me] - wk[o] >= c["by"] - 1e-9


def _sleeper_says(sc: dict, st: dict, wk: dict, res: dict) -> bool:
    me = sc["team_id"]
    if not all(_sleeper_cond(c, me, st, wk, res) for c in sc.get("all_of", [])):
        return False
    return any(all(_sleeper_cond(c, me, st, wk, res) for c in alt) for alt in sc["any_of"])


def _samples(sleeper: dict, dist: str, n: int, seed: int):
    rng = random.Random(seed)
    teams = sleeper["teams"]
    for _ in range(n):
        if dist == "normal":
            wk = {t.team_id: round(max(30.0, rng.gauss(122.75, 29.63)), 2) for t in teams}
        else:
            wk = {t.team_id: round(rng.uniform(20, 240), 2) for t in teams}
        res = {}
        for a, b in sleeper["remaining"]:
            res[a], res[b] = ("win", "loss") if wk[a] > wk[b] else ("loss", "win")
        if any(wk[a] == wk[b] for a, b in sleeper["remaining"]):
            continue
        order = sorted(
            teams,
            key=lambda t: (-(t.wins + (res[t.team_id] == "win")), -(t.points_for + wk[t.team_id])),
        )
        yield wk, res, [t.team_id for t in order]


@pytest.mark.parametrize(("dist", "seed"), [("normal", 3), ("uniform", 7)])
def test_oracle_property(sleeper: dict, dist: str, seed: int) -> None:
    """Sleeper's paths ⇒ our goal; our DNF ⇔ the goal (sound and complete, no tied games)."""
    fx = sleeper["fx"]
    st = {t.team_id: t.points_for for t in sleeper["teams"]}
    by_id = {t.team_id: t for t in sleeper["teams"]}
    ours = playoff_scenarios(sleeper["teams"], sleeper["remaining"], 6)
    assert ours is not None
    byes = fx["bye_count"]
    for wk, res, order in _samples(sleeper, dist, 6000, seed):
        top = set(order[:byes])
        for sc in fx["scenarios"]:
            if _sleeper_says(sc, st, wk, res):
                assert sc["team_id"] in top, (sc["team_id"], wk)
        for e in ours:
            hit = any(
                term_holds(p["_term"], e["team_id"], by_id, sleeper["remaining"], wk)
                for p in e["paths"]
            )
            assert hit == (e["team_id"] in top), (e["team_id"], wk)


def test_oracle_badges(sleeper: dict) -> None:
    race = playoff_race(sleeper["teams"], sleeper["remaining"], 6)
    assert race is not None
    badges = sleeper["fx"]["standings_badges_visible"]
    assert "seed-1" in badges["202"] and _status(race, 202) == "clinched_bye"
    for tid in ("194", "195", "197"):
        assert "clinched" in badges[tid] and _status(race, int(tid)) == "clinched"
    sleeper_cards = {sc["team_id"] for sc in sleeper["fx"]["scenarios"]}
    ours = playoff_scenarios(sleeper["teams"], sleeper["remaining"], 6)
    assert {e["team_id"] for e in ours or []} == sleeper_cards


def test_oracle_paths_minimal(sleeper: dict) -> None:
    """Dropping any one condition from any path breaks it (found by wide sampling)."""
    ours = playoff_scenarios(sleeper["teams"], sleeper["remaining"], 6)
    assert ours is not None
    by_id = {t.team_id: t for t in sleeper["teams"]}
    samples = list(_samples(sleeper, "uniform", 20000, 11))
    for e in ours:
        for p in e["paths"]:
            for lit in p["_term"]:
                weaker = p["_term"] - {lit}
                assert any(
                    term_holds(weaker, e["team_id"], by_id, sleeper["remaining"], wk)
                    and e["team_id"] not in order[:2]
                    for wk, _res, order in samples
                ), (e["team_id"], p["conditions"], lit)


def test_oracle_plausibility_and_phrasing(sleeper: dict) -> None:
    sc = playoff_scenarios(sleeper["teams"], sleeper["remaining"], 6, score_dist=(122.75, 29.63))
    e194 = _entry(sc, 194, "bye")
    assert e194 is not None and len(e194["paths"]) == 1
    assert e194["paths"][0]["conditions"] == [{"kind": "result", "team_id": 194, "result": "win"}]
    assert 0.45 < e194["paths"][0]["plausibility"] < 0.55
    # Sleeper's own phrasing for 199: "Outscore 197 by 3.27+", "stay ahead of 200 (lead 11.20)".
    e199 = _entry(sc, 199, "bye")
    assert e199 is not None
    shared = e199["shared"]
    assert {"kind": "outscore", "team_id": 199, "other_id": 197, "by": 3.27} in shared
    # Sleeper also lists "stay ahead of 194 (lead 37.10)"; we drop it as implied: 197 beats
    # 194 in that path, and outscoring 197 already puts 199 ahead of 194 on PF.
    assert not any(c.get("other_id") == 194 for c in shared)
    for e in sc or []:
        for p in e["paths"]:
            assert p["plausibility"] is not None
            assert p["long_shot"] == (p["plausibility"] < 0.001)
