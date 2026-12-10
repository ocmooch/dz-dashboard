"""H2: a Sleeper week still in progress is never a result on the player page."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.sleeper_fixture import SLEEPER_YEAR
from tests.test_d2_source_neutral_points import scored_mixed_db  # noqa: F401 (fixture)
from tests.test_d3_current_season import PENDING_WEEK, _client_for, _data, _rows

if TYPE_CHECKING:
    from pathlib import Path


def test_player_scoring_omits_pending_week(scored_mixed_db: Path) -> None:  # noqa: F811
    rostered = _rows(
        scored_mixed_db,
        "SELECT DISTINCT player_id FROM team_rosters WHERE season_year=? AND week=? "
        "AND player_id IS NOT NULL AND extra_data LIKE '%platform_points%' ORDER BY player_id",
        SLEEPER_YEAR,
        PENDING_WEEK,
    )
    assert rostered, "fixture has no player rostered in the pending week"
    checked = 0
    for c in _client_for(scored_mixed_db):
        for (pid,) in rostered[:10]:
            data = _data(c, f"/v1/players/{pid}/scoring?season={SLEEPER_YEAR}")
            if not data["available"]:
                continue
            weeks = [w["week"] for w in data["weeks"]]
            assert PENDING_WEEK not in weeks, (pid, weeks)
            total = round(sum(w["points"] for w in data["weeks"] if w["points"] is not None), 2)
            assert data["total_points"] == total
            checked += 1
    assert checked, "no rostered player had an available Sleeper-season series"
