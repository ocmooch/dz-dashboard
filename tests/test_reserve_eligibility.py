"""Reserve (IR) slot eligibility: the qualifying flag, or an IR HOLD for a strategic lock."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from ff_dashboard.analytics.injuries import injury_fields
from ff_dashboard.analytics.matchups import _score_context
from ff_dashboard.analytics.reserve_eligibility import (
    HOLD_LABEL,
    classify_reserve,
    reserve_rules,
)
from ff_dashboard.analytics.status_timeline import badge_fields, sleeper_status_fields

# This league's 2026 Sleeper settings.
SETTINGS = {
    "settings": {
        "reserve_slots": 2,
        "reserve_allow_out": 0,
        "reserve_allow_doubtful": 0,
        "reserve_allow_sus": 1,
        "reserve_allow_na": 1,
        "reserve_allow_dnr": 1,
        "reserve_allow_cov": 0,
    }
}
RULES = reserve_rules(SETTINGS)


def _classify(status: str | None, *, slot: str = "RES", snapshot: bool = True) -> object:
    return classify_reserve(
        roster_slot=slot, rules=RULES, sleeper_status=status, has_snapshot=snapshot
    )


def _context(**overrides: object) -> tuple[str | None, str | None]:
    base: dict[str, object] = {
        "data_context": None,
        "league_points": None,
        "zero_reason": "did_not_play",
        "zero_detail": None,
        "nfl_opponent": "SF",
        "nfl_game_status": None,
        "roster_slot": "RES",
        "roster_status": None,
        "roster_status_label": None,
        "reserve_eligibility_status": "IR",
        "injury_payload": injury_fields(None),
        "player_played": False,
    }
    base.update(overrides)
    return _score_context(**base)  # type: ignore[arg-type]


def test_rules_follow_league_settings() -> None:
    assert frozenset({"IR", "PUP", "SUS", "NA", "DNR"}) == RULES


def test_no_rules_for_nfl_com_seasons() -> None:
    assert reserve_rules(None) is None
    assert reserve_rules({"settings": {"num_teams": 12}}) is None


def test_eligible_statuses_keep_their_flag() -> None:
    for raw, flag in (("IR", "IR"), ("Sus", "SUS"), ("NA", "NA"), ("PUP", "PUP")):
        d = _classify(raw)
        assert d is not None and d.eligible and d.flag == flag  # type: ignore[attr-defined]


def test_disallowed_and_missing_statuses_are_ineligible() -> None:
    for raw in ("Out", "Doubtful", "Questionable", "COV", None):
        d = _classify(raw)
        assert d is not None and not d.eligible  # type: ignore[attr-defined]


def test_nothing_to_judge_without_snapshot_or_reserve_slot() -> None:
    assert _classify("IR", snapshot=False) is None
    assert _classify("IR", slot="BN") is None
    assert _classify("IR", slot="TAXI") is None
    assert (
        classify_reserve(roster_slot="RES", rules=None, sleeper_status="IR", has_snapshot=True)
        is None
    )


def test_ir_player_on_injury_report_shows_ir_not_inj() -> None:
    # Tracy, 2026 W13: Sleeper IR, nflverse Doubtful / limited practice (designated to return).
    label, detail = _context(
        reserve=_classify("IR"),
        injury_payload=injury_fields(
            SimpleNamespace(
                report_status="Doubtful",
                report_primary_injury="Hamstring",
                report_secondary_injury=None,
                practice_status="Limited Participation in Practice",
            )
        ),
    )
    assert label == "IR"
    assert detail is not None
    assert "eligible" in detail
    assert "Doubtful" in detail


def test_ineligible_player_held_in_reserve_is_an_ir_hold() -> None:
    label, detail = _context(reserve=_classify("Questionable"))
    assert label == HOLD_LABEL
    assert detail is not None
    assert "placement is accurate" in detail
    assert "Questionable" in detail


def test_eligible_on_wednesday_but_played_is_an_ir_hold() -> None:
    label, detail = _context(
        reserve=_classify("IR"), zero_reason=None, league_points=15.7, player_played=True
    )
    assert label == HOLD_LABEL
    assert detail is not None
    assert "after activation" in detail
    assert "excluded from bench/optimal" in detail


def test_bye_still_wins_over_reserve() -> None:
    label, _ = _context(reserve=_classify("IR"), zero_reason="bye")
    assert label == "Bye"


def test_without_a_verdict_the_old_reserve_badge_stands() -> None:
    label, _ = _context(reserve=None)
    assert label == "RES"


def test_sleeper_raw_status_is_internal() -> None:
    snap = SimpleNamespace(
        injury_status="Doubtful",
        injury_body_part=None,
        practice_participation=None,
        depth_chart_position=None,
        depth_chart_order=None,
        nfl_team=None,
        as_of_date=date(2026, 12, 2),
    )
    fields = sleeper_status_fields(snap)  # type: ignore[arg-type]
    assert fields["raw_status"] == "Doubtful"
    merged = {
        **injury_fields(None),
        "injury_source": None,
        "injury_as_of": None,
        "sleeper_roster_status": None,
        "sleeper_status": "IR",
        "sleeper_as_of": date(2026, 12, 2),
    }
    out = badge_fields(merged)  # type: ignore[arg-type]
    assert not any(k.startswith("sleeper_") for k in out)
