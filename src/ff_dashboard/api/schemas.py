"""Pydantic response models for the dashboard analytics API.

The success envelope, ``Meta``, and ``ErrorBody`` are reused verbatim from
Phase 1 (``ff_pipeline.api.schemas``) so the dashboard's contract is identical
to the read API — one source of truth, no copy-drift. Everything below is
analytics-specific and additive.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from ff_pipeline.api.schemas import (
    Envelope,
    ErrorBody,
    HealthResponse,
    Meta,
    PlayerLite,
    PlayerOut,
    SeasonTotal,
    TopScorer,
)
from pydantic import BaseModel, ConfigDict

__all__ = [
    "Coverage",
    "CoverageFeedCell",
    "CoverageMatrix",
    "CoverageRelevance",
    "Envelope",
    "ErrorBody",
    "HealthResponse",
    "IdentitySplitCandidate",
    "IdentitySplitMember",
    "LatestRun",
    "Meta",
    "MetaResponse",
    "PlayerLite",
    "PlayerOut",
    "SeasonTotal",
    "TopScorer",
]


# ---------------------------------------------------------------------------
# Meta / coverage (powers the "data as of" indicator + gap banners)
# ---------------------------------------------------------------------------


class LatestRun(BaseModel):
    run_id: int | None = None
    status: str | None = None
    mode: str | None = None
    started_at: str | None = None
    finished_at: str | None = None


class Coverage(BaseModel):
    """What in the database is trustworthy, partial, or absent.

    Mirrors the reliability map in ``docs/03_DATA_ACCESS.md`` so the frontend
    can render honest gap affordances rather than fabricated zeros.
    """

    seasons_present: list[int]
    seasons_scored: list[int]
    scored_year_min: int | None = None
    scored_year_max: int | None = None
    reconstruction_complete: bool
    availability_current_season_only: bool = True
    dst_scoring_complete: bool = False


class IdentitySplitMember(BaseModel):
    player_id: int
    name_full: str
    position: str | None = None
    nfl_team: str | None = None
    gsis_id: str | None = None
    nfl_com_player_id: str | None = None
    rostered: bool = False
    scored: bool = False
    injured: bool = False


class IdentitySplitCandidate(BaseModel):
    name_full: str
    reason: str
    members: list[IdentitySplitMember]


class SourceIdentityMismatch(BaseModel):
    player_id: int
    name_full: str
    position: str | None = None
    rookie_year: int | None = None
    last_season: int | None = None
    first_observed_season: int
    last_observed_season: int
    nfl_com_player_id: str
    gsis_id: str | None = None
    roster_row_count: int
    transaction_row_count: int
    draft_pick_count: int
    reason: str


class SeasonPositionDivergenceSeason(BaseModel):
    season_year: int
    season_position: str


class SeasonPositionDivergence(BaseModel):
    player_id: int
    name_full: str
    snapshot_position: str | None = None
    divergent_season_count: int
    divergent_seasons: list[SeasonPositionDivergenceSeason]


class CoverageRelevance(BaseModel):
    total_players: int
    league_rostered_players: int
    league_relevant_players: int
    excluded_players: int
    identity_split_candidate_count: int
    identity_split_candidates: list[IdentitySplitCandidate]
    source_identity_mismatch_count: int
    source_identity_mismatches: list[SourceIdentityMismatch]
    season_position_divergence_count: int
    season_position_divergences: list[SeasonPositionDivergence]


class CoverageFeedCell(BaseModel):
    season_year: int
    week: int
    status: str
    reason: str | None = None
    row_count: int
    projected_points_count: int | None = None
    projected_stats_count: int | None = None
    # Projections feed only: real-projection count per source (e.g. sleeper,
    # espn) for provenance; the totals above are unchanged.
    real_by_source: dict[str, int] | None = None


# ---------------------------------------------------------------------------
# Provenance + capabilities (Sleeper D1)
# ---------------------------------------------------------------------------


class Capability(BaseModel):
    """One capability for one season. ``state`` mirrors upstream ``season_capabilities``:
    available | partial | derived | not_yet | not_on_platform | not_used. ``not_used`` has no
    note and renders nothing."""

    state: str
    note: str | None = None


SeasonCapabilities = dict[str, Capability]


class PlatformEra(BaseModel):
    platform: str
    label: str
    start_year: int
    end_year: int | None = None


class CapabilityMatrixSeason(BaseModel):
    season_id: int
    season_year: int
    platform: str
    platform_label: str
    cells: SeasonCapabilities


class CapabilityMatrix(BaseModel):
    keys: list[str]
    seasons: list[CapabilityMatrixSeason]


class CoverageMatrix(BaseModel):
    relevance: CoverageRelevance
    feeds: dict[str, list[CoverageFeedCell]]
    reason_codes: dict[str, str]
    season_platforms: dict[int, str] = {}
    capabilities: dict[int, SeasonCapabilities] = {}


class MetaResponse(BaseModel):
    latest_run: LatestRun
    coverage: Coverage
    platform_eras: list[PlatformEra] = []
    current_season_id: int | None = None
    current_week: int | None = None


# ---------------------------------------------------------------------------
# Commissioner history
# ---------------------------------------------------------------------------


class CommissionerTerm(BaseModel):
    owner_id: int
    owner_name: str
    from_year: int
    to_year: int | None = None
    seasons: int
    notes: str | None = None


# ---------------------------------------------------------------------------
# Shared references
# ---------------------------------------------------------------------------


class TeamRef(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None


class SackoRef(TeamRef):
    """The Sacko (toilet-bowl loser). ``source`` is "derived" (from the bracket), "recorded"
    (the stored last-place team, where the bracket can't be split) or "official" (the platform's
    bracket decided it; Sleeper)."""

    source: str | None = None


class PartialSeason(BaseModel):
    season_year: int
    # The in-progress season counts through its last finalized week (0 = none final yet).
    through_week: int


class AggregationNote(BaseModel):
    """How a cross-season payload treated seasons that differ (Sleeper D4, `01` §5).

    Present only when something was excluded or partially counted; null otherwise."""

    used_seasons: list[int]
    excluded_seasons: list[int] = []
    partial_seasons: list[PartialSeason] = []
    # in_progress_partial | season_totals_exclude_in_progress (copy in the SPA's lib/platform.ts)
    reason: str


class ScoringEra(BaseModel):
    """Contiguous seasons with the same stored scoring rules (the rules-era marker)."""

    era_id: int
    label: str  # "2011-2020" (en dash); open-ended "2026-" while that era's season is in progress
    start: int
    end: int | None = None


class OwnerRef(BaseModel):
    owner_id: int
    display_name: str | None = None


# ---------------------------------------------------------------------------
# Seasons & standings
# ---------------------------------------------------------------------------


class SeasonListItem(BaseModel):
    season_id: int
    season_year: int
    status: str | None = None
    is_scored: bool
    champion: TeamRef | None = None
    platform: str | None = None
    platform_label: str | None = None
    capabilities: SeasonCapabilities | None = None


class SeasonList(BaseModel):
    seasons: list[SeasonListItem]


class SeasonSummary(BaseModel):
    season_id: int
    season_year: int
    status: str | None = None
    regular_season_weeks: int | None = None
    playoff_weeks: int | None = None
    champion: TeamRef | None = None
    runner_up: TeamRef | None = None
    last_place: TeamRef | None = None
    platform: str | None = None
    platform_label: str | None = None
    capabilities: SeasonCapabilities | None = None


class Streak(BaseModel):
    result: str | None = None
    length: int = 0


class StandingRow(BaseModel):
    rank: int
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    wins: int
    losses: int
    ties: int
    points_for: float
    points_against: float
    win_pct: float
    streak: Streak
    final_rank: int | None = None
    # True when this row's team was the season's Sacko (toilet-bowl loser / recorded
    # last place); only set on a completed season. The 💩 anti-trophy.
    is_sacko: bool = False
    conference_id: int | None = None
    conference_name: str | None = None
    # Potential points (best possible lineup), the BFF's one method for every era; None = gap.
    # ``potential_points_official`` is the platform's own figure (Sleeper), a cross-check only.
    potential_points: float | None = None
    potential_points_official: float | None = None
    # M3 playoff race (Sleeper seasons with a stored field size; None = gap, never 0/alive).
    # ``seed`` is the current seed (provisional while the race is active) or None outside the
    # field; ``seed_range`` [best, worst] with field+1 meaning "out" (exact method only).
    seed: int | None = None
    seed_range: list[int] | None = None
    playoff_status: Literal["clinched_bye", "clinched", "alive", "eliminated"] | None = None


class ScenarioCondition(BaseModel):
    # "result": team_id's remaining game result. "stay_ahead": team_id keeps its season-PF lead
    # ``lead`` over other_id. "outscore": team_id outscores other_id by ``by``+ over the games left.
    kind: Literal["result", "stay_ahead", "outscore"]
    team_id: int
    result: Literal["win", "loss"] | None = None
    other_id: int | None = None
    lead: float | None = None
    by: float | None = None


class ScenarioPath(BaseModel):
    conditions: list[ScenarioCondition]
    # Chance of this path under the season's weekly score distribution; None when not modelled.
    plausibility: float | None = None
    # Below the long-shot threshold: the SPA collapses it (never dropped).
    long_shot: bool = False


class PlayoffScenario(BaseModel):
    team_id: int
    goal: Literal["bye", "berth"]
    # Conditions every path shares (stated once), then any one of ``paths`` (fewest first).
    shared: list[ScenarioCondition] = []
    paths: list[ScenarioPath]


class Standings(BaseModel):
    season_id: int
    season_year: int
    through_week: int
    # The first unfinished week of an in-progress season ("awaiting final"); it is unscored
    # and counted nowhere. None for a final season.
    pending_week: int | None = None
    regular_season_weeks: int
    rank_basis: str  # "final_rank" | "computed"
    tiebreak_caveat: bool
    rows: list[StandingRow]
    # Counted weeks where a bench slot may really be IR (Sleeper ``bench_or_reserve``), so the
    # computed potential points may exceed the platform's. Empty when none.
    potential_points_uncertain_weeks: list[int] = []
    # "official" (platform-recorded) | "derived" (reviewed NFL.com history) | None (no divisions).
    division_source: Literal["official", "derived"] | None = None
    # M3 playoff race. All None on legacy seasons and on an earlier as-of-week view.
    playoff_field_size: int | None = None
    playoff_bye_count: int | None = None
    playoff_race_method: Literal["final", "exact", "bounds"] | None = None
    # True while the race counts unfinished games (seeds/ranges are current state).
    playoff_race_provisional: bool = False
    # Clarity gate: "early" (quiet), "open" (scenarios), "final" (regular season over).
    playoff_race_phase: Literal["early", "open", "final"] | None = None
    # Only in the "open" phase with the exact method.
    playoff_scenarios: list[PlayoffScenario] | None = None


class TimelinePoint(BaseModel):
    week: int
    rank: int
    points_for: float


class TimelineTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    points: list[TimelinePoint]


class StandingsTimeline(BaseModel):
    season_id: int
    season_year: int
    regular_season_weeks: int
    teams: list[TimelineTeam]


class StandingsInsightTeam(BaseModel):
    team_id: int
    owner_id: int
    owner_name: str | None = None
    team_name: str | None = None
    actual_wins: float
    all_play_win_pct: float
    expected_wins: float
    luck_delta: float
    points_for_rank: int
    standings_rank: int


class StandingsInsights(BaseModel):
    season_id: int
    season_year: int
    through_week: int
    available: bool
    reason: str | None = None
    most_robbed: StandingsInsightTeam | None = None
    most_blessed: StandingsInsightTeam | None = None
    teams: list[StandingsInsightTeam]


# --- Insights Lab (non-viz "discovery engine" exhibits) --------------------
# A structured finding computed by analytics/insights.py. `facts` are the
# traceable numbers; `narration` is presentation prose built only from them
# (template now, LLM later) — the same "no math in the narrator" trust seam.
class InsightFact(BaseModel):
    label: str
    value: str | float | int
    unit: str | None = None


class InsightProvenance(BaseModel):
    metric: str  # the analytics primitive the facts trace to
    endpoint: str  # the view that serves the same numbers


class InsightSubject(BaseModel):
    owner_id: int | None = None
    owner_name: str | None = None


class Insight(BaseModel):
    kind: str  # "schedule_luck" | "draft_market"
    title: str
    narration: str
    facts: list[InsightFact]
    subject: InsightSubject | None = None
    provenance: InsightProvenance
    confidence: str  # "high" | "medium" | "low" — reflects data quality, not effect size


class LabInsights(BaseModel):
    season_id: int
    season_year: int | None = None
    available: bool
    insights: list[Insight]
    notes: list[str] = []  # season-level honesty notes (e.g. limited ADP coverage)


class WeeklyScorePoint(BaseModel):
    week: int
    score: float | None = None
    is_playoff: bool = False


class WeeklyScoreTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    scores: list[WeeklyScorePoint]


class SeasonWeeklyScores(BaseModel):
    season_id: int
    season_year: int
    regular_season_weeks: int
    available: bool
    reason: str | None = None
    teams: list[WeeklyScoreTeam]


class EfficiencyTeam(BaseModel):
    team_id: int
    owner_id: int
    owner_name: str | None = None
    team_name: str | None = None
    # Started ("captured") points vs the optimal-lineup points, and their ratio.
    captured: float
    optimal: float
    efficiency_pct: float
    points_for: float
    weeks: int


class SeasonEfficiency(BaseModel):
    season_id: int
    season_year: int
    available: bool
    reason: str | None = None
    teams: list[EfficiencyTeam]


class BracketTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None
    score: float | None = None
    is_winner: bool = False
    # True on the toilet-bowl loser — the season's Sacko (💩).
    is_sacko: bool = False
    conference_name: str | None = None
    # Playoff seed from the standings, only when it fits the bracket (None = not seeded).
    seed: int | None = None


class ByeTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None
    conference_name: str | None = None
    seed: int | None = None


class BracketGame(BaseModel):
    # None for an official bracket game whose week hasn't been played yet (Sleeper D5).
    matchup_id: int | None = None
    is_playoff: bool = False
    is_consolation: bool | None = None
    game_label: str | None = None  # "Championship", "3rd Place", "7th Place", etc.
    team_a: BracketTeam | None = None
    team_b: BracketTeam | None = None
    winner_team_id: int | None = None
    # Official brackets only: the place the winner takes (1 = title game), and an unfinished week.
    placement: int | None = None
    week_pending: bool = False


class BracketRound(BaseModel):
    round_num: int
    round_label: str  # "First Round", "Semifinals", "Finals"
    bye_teams: list[ByeTeam] = []
    games: list[BracketGame]


class BracketSection(BaseModel):
    size: int
    rounds: list[BracketRound]
    bye_teams: list[ByeTeam] = []


class SeasonBracket(BaseModel):
    season_id: int
    season_year: int
    regular_season_weeks: int
    available: bool
    reason: str | None = None
    caveat: str
    consolation_distinguished: bool = False
    playoff_bracket: BracketSection | None = None
    consolation_bracket: BracketSection | None = None
    # "official" = the platform's recorded brackets (Sleeper); "derived" = rebuilt from who played
    # whom (NFL.com). ``is_provisional``: an active season's seeds/pairings, subject to change.
    source: Literal["official", "derived"] = "derived"
    is_provisional: bool = False


# ---------------------------------------------------------------------------
# Season conferences
# ---------------------------------------------------------------------------


class ConferenceTeam(BaseModel):
    rank: int
    overall_rank: int
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    wins: int
    losses: int
    ties: int
    points_for: float
    points_against: float
    win_pct: float
    streak: Streak
    final_rank: int | None = None
    # True when this team was the season's Sacko (toilet-bowl loser) — the 💩.
    is_sacko: bool = False
    conference_rank: int
    division_wins: int
    division_losses: int
    division_ties: int
    # Same figures as the standings rows: computed headline, platform cross-check (A8).
    potential_points: float | None = None
    potential_points_official: float | None = None


class ConferenceSection(BaseModel):
    conference_id: int
    division_number: int
    name: str | None = None  # null for 2010's unnamed divisions
    teams: list[ConferenceTeam]


class SeasonConferences(BaseModel):
    season_id: int
    season_year: int
    through_week: int
    regular_season_weeks: int
    available: bool
    reason: str | None = None
    mapping_issues: list[str] = []
    conferences: list[ConferenceSection]


# ---------------------------------------------------------------------------
# League history, rules/eras, and stories
# ---------------------------------------------------------------------------


class DataCaveat(BaseModel):
    code: str
    label: str
    scope: str


class LeagueInfo(BaseModel):
    league_id: str
    name: str
    platform: str | None = None
    start_year: int | None = None
    current_year: int | None = None
    season_count: int


class LeagueChangeDetail(BaseModel):
    category: str
    title: str
    summary: str
    before: str | None = None
    after: str | None = None
    source: str
    certainty: str
    changed_at: str | None = None
    participants_joined: list[str] | None = None
    participants_left: list[str] | None = None
    description_gap: bool = False
    # Tiered-classifier fields (defaulted so state-derived details stay valid).
    tier: str = "T3"  # "T1" | "T2" | "T3"
    human_label: str | None = None
    phase: str | None = None  # "in_season" | "off_season"
    event_group_key: str | None = None
    missing_context: bool = False
    members: list["LeagueChangeDetail"] = []
    canonical_type: str | None = None


class SeasonChangeFlags(BaseModel):
    league_size_changed: bool = False
    schedule_changed: bool = False
    scoring_availability_changed: bool = False
    details: list[LeagueChangeDetail] = []


class LeagueTimelineSeason(BaseModel):
    season_id: int
    season_year: int
    status: str | None = None
    league_size: int
    regular_season_weeks: int | None = None
    playoff_weeks: int | None = None
    championship_week: int | None = None
    champion: TeamRef | None = None
    runner_up: TeamRef | None = None
    last_place: TeamRef | None = None
    # The Sacko (toilet-bowl loser); derived or recorded (see ``SackoRef.source``).
    sacko: SackoRef | None = None
    is_scored: bool
    # Division *structure* for the season (e.g. "2 divisions of 6", "No divisions");
    # the rotating division names are display-only and live in the conferences view.
    division_structure: str | None = None
    schedule_source: str
    scoring_provenance: str
    verification_status: str
    source: str
    era_id: str
    changes: SeasonChangeFlags
    platform: str | None = None
    platform_label: str | None = None
    capabilities: SeasonCapabilities | None = None


class LeagueOverview(BaseModel):
    league_id: str
    name: str
    platform: str | None = None
    start_year: int | None = None
    current_year: int | None = None
    season_count: int
    league_size_min: int | None = None
    league_size_max: int | None = None
    completed_seasons: int
    scored_seasons: int
    champions_recorded: int
    current_era: dict[str, Any] | None = None
    data_caveats: list[DataCaveat]
    commissioners: list[CommissionerTerm] = []


class LeagueTimeline(BaseModel):
    league: LeagueInfo
    seasons: list[LeagueTimelineSeason]


class LeagueEra(BaseModel):
    era_id: str
    label: str
    # The highly-significant playstyle change that opens this era versus the prior one.
    defining_change: str = "Earliest recorded ruleset"
    start_year: int
    end_year: int
    season_years: list[int]
    # Playstyle traits that define the era (None when the DB can't prove one).
    ppr: str | None = None
    lineup: str | None = None
    waiver_system: str | None = None
    # Division structure when constant across the era; None when the era straddles a
    # structural change (the inline ``divisions`` change-event names that transition).
    division_structure: str | None = None
    league_size: int
    regular_season_weeks: int | None = None
    playoff_weeks: int | None = None
    scoring_provenance: str
    verification_status: str
    certainty: str


class LeagueEraChange(BaseModel):
    season_year: int
    league_size_changed: bool = False
    schedule_changed: bool = False
    scoring_availability_changed: bool = False
    platform_changed: bool = False
    details: list[LeagueChangeDetail] = []


class LeagueEras(BaseModel):
    league: LeagueInfo
    eras: list[LeagueEra]
    changes: list[LeagueEraChange]


class PlatformAccount(BaseModel):
    """A manager's account on one platform. Never a username or user id (D1 decision 2)."""

    platform: str
    label: str
    first_season: int | None = None
    last_season: int | None = None


class ManagerIdentity(BaseModel):
    manager_id: int
    display_name: str | None = None
    human_name: str | None = None
    aliases: list[str] = []
    nfl_user_id: str | None = None
    active_years: list[int]
    joined_year: int | None = None
    left_year: int | None = None
    is_active: bool
    team_names: list[str]
    seasons_managed: int
    identity_source: str
    platform_accounts: list[PlatformAccount] = []


class ManagerDirectory(BaseModel):
    managers: list[ManagerIdentity]


class StoryCard(BaseModel):
    model_config = ConfigDict(extra="allow")

    story_id: str
    title: str
    available: bool
    reason: str | None = None
    season_year: int | None = None
    week: int | None = None
    matchup_id: int | None = None
    metric_label: str
    metric_value: float | int | None = None
    # "points" prints with decimals; "count" (games, names) prints as a whole number.
    metric_unit: Literal["points", "count"] | None = None
    primary_team: TeamRef | None = None
    secondary_team: TeamRef | None = None
    primary_owner: OwnerRef | None = None
    caveat: str | None = None
    # Rules-era marker for a game-scoped card (null without stored rules).
    scoring_era: ScoringEra | None = None


class LeagueStories(BaseModel):
    stories: list[StoryCard]
    # Distinct scoring eras across played seasons; the SPA shows era chips only when > 1.
    scoring_era_count: int = 0
    aggregation_note: AggregationNote | None = None


# ---------------------------------------------------------------------------
# Owners
# ---------------------------------------------------------------------------


class TrophyEntry(BaseModel):
    season_year: int | None = None
    team_name: str | None = None
    finish: int | None = None
    is_champion: bool
    # The 💩 anti-trophy: this season ended with the Sacko (toilet-bowl loser).
    is_sacko: bool = False


class OwnerConsistency(BaseModel):
    available: bool
    reason: str | None = None
    # Legacy raw spread of weekly scores. Kept for compatibility, but the manager
    # page now leads with week-relative profile fields below.
    weekly_points_stdev: float | None = None
    rank_among_owners: int | None = None
    best_season_year: int | None = None
    best_season_points_for: float | None = None
    signature: str | None = None
    weeks_sampled: int = 0
    top_week_rate: float | None = None
    floor_week_rate: float | None = None
    above_median_rate: float | None = None
    average_weekly_rank: float | None = None
    weekly_volatility: float | None = None


class OwnerCareer(BaseModel):
    owner_id: int
    display_name: str | None = None
    seasons_played: int
    total_wins: int
    total_losses: int
    total_ties: int
    total_points_for: float
    championships: int
    # Count of Sacko (last-place / toilet-bowl) seasons — the anti-championship.
    sackos: int = 0
    best_finish: int | None = None
    avg_finish: float | None = None
    latest_team_id: int | None = None
    # Whether the manager is still in the league, and whether they qualify for the
    # all-time "best of" rankings (active, or a significant stint) — the managers
    # table reads ``qualified`` so a short-stint departed owner is shown but never
    # crowned above an active or legacy manager.
    is_active: bool = True
    qualified: bool = True
    trophy_case: list[TrophyEntry] = []
    consistency: OwnerConsistency | None = None
    commissioner_terms: list[CommissionerTerm] = []
    aggregation_note: AggregationNote | None = None


class OwnersList(BaseModel):
    owners: list[OwnerCareer]
    aggregation_note: AggregationNote | None = None


class OwnerSeasonRow(BaseModel):
    season_id: int
    season_year: int | None = None
    team_id: int
    team_name: str | None = None
    wins: int
    losses: int
    ties: int
    points_for: float
    final_rank: int | None = None
    made_playoffs: bool | None = None
    # Derived finish label: "Champion" / "Sacko" / "Runner-up" / "3rd place" / "Nth".
    # null (a gap, never 0) for an in-progress or rank-less season.
    result: str | None = None
    is_champion: bool
    # True when this team was the season's Sacko (toilet-bowl loser).
    is_sacko: bool = False


class OwnerSeasons(BaseModel):
    owner_id: int
    display_name: str | None = None
    seasons: list[OwnerSeasonRow]
    aggregation_note: AggregationNote | None = None


class TeamsIndexRow(OwnerSeasonRow):
    """One team (an owner's season entry) for the Teams browser.

    The owner-season row plus owner identity, so the SPA can group the flat list
    by season or by owner without further lookups or math.
    """

    owner_id: int
    owner_name: str | None = None
    # Owner activity + grouping prominence (2 active / 1 long-tenured departed /
    # 0 short-stint departed), so the "By owner" view orders its groups by
    # prominence — an active or legacy manager never sits below a short-stint
    # departed one — and can flag former owners. See ``common.owner_prominence_map``.
    owner_is_active: bool = True
    owner_prominence: int = 2


class TeamsIndex(BaseModel):
    teams: list[TeamsIndexRow]
    aggregation_note: AggregationNote | None = None


class TrajectoryPoint(BaseModel):
    season_year: int | None = None
    final_rank: int | None = None
    points_for: float


class OwnerTrajectory(BaseModel):
    owner_id: int
    display_name: str | None = None
    points: list[TrajectoryPoint]
    aggregation_note: AggregationNote | None = None


class OwnerStory(BaseModel):
    """The "Your Story" lead band on a manager profile.

    Each superlative is its own rich, deep-linkable object (matchup_id, opponent
    ref, scores) or ``None`` when it does not clear its min-sample bar — never a
    forced 0 or fake value. The frontend reads each field and renders the line only
    when present, so the model stays extra-permissive rather than enumerating a
    class per superlative.
    """

    model_config = ConfigDict(extra="allow")

    owner: OwnerRef
    available: bool
    aggregation_note: AggregationNote | None = None
    signature_win: dict[str, Any] | None = None
    heartbreak: dict[str, Any] | None = None
    high_water_mark: dict[str, Any] | None = None
    nemesis: dict[str, Any] | None = None
    favorite_victim: dict[str, Any] | None = None
    luckiest_season: dict[str, Any] | None = None
    unluckiest_season: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Power ranking
# ---------------------------------------------------------------------------


class PowerRow(BaseModel):
    rank: int
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    wins: int
    losses: int
    ties: int
    points_for: float
    power_score: float
    points_for_per_game: float
    all_play_win_pct: float
    win_pct: float
    recent_points_for_per_game: float
    z_points_for: float
    z_all_play_win_pct: float
    z_win_pct: float
    z_recent: float
    standings_rank: int
    rank_delta: int  # standings_rank - power_rank; >0 = model rates above record


class PowerRanking(BaseModel):
    season_id: int
    season_year: int
    through_week: int
    regular_season_weeks: int
    weights: dict[str, float]
    explainer: str
    rows: list[PowerRow]


class PowerTimelinePoint(BaseModel):
    week: int
    rank: int
    power_score: float


class PowerTimelineTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    points: list[PowerTimelinePoint]


class PowerTimeline(BaseModel):
    season_id: int
    season_year: int
    regular_season_weeks: int
    teams: list[PowerTimelineTeam]


# ---------------------------------------------------------------------------
# Head-to-head & rivalries
# ---------------------------------------------------------------------------


class H2HMeeting(BaseModel):
    """A single oriented meeting reference (deep-linkable via ``matchup_id``)."""

    season_year: int | None = None
    week: int | None = None
    matchup_id: int | None = None
    margin_for_a: float | None = None
    # Full-meeting context — set on the chronological ``meetings`` list (the
    # closest/lopsided/highest refs leave these at their defaults).
    a_score: float | None = None
    b_score: float | None = None
    is_playoff: bool = False
    is_championship: bool = False


class HeadToHead(BaseModel):
    model_config = ConfigDict(extra="allow")

    owner_a: OwnerRef
    owner_b: OwnerRef
    available: bool
    games_played: int
    reason: str | None = None
    # Signed aggregate margin across all meetings (null on the no-meetings gap).
    cumulative_margin_for_a: float | None = None
    # The nearest meeting (smallest |margin|), oriented to A. The lopsided and
    # highest-scoring meetings remain extra fields on the payload.
    closest_meeting: H2HMeeting | None = None
    # Every meeting, chronological, oriented to A — drives the rivalry margin line.
    meetings: list[H2HMeeting] = []
    aggregation_note: AggregationNote | None = None


class RivalryCell(BaseModel):
    a: int
    b: int
    games: int
    a_win_pct: float | None = None


class RivalryOwner(OwnerRef):
    # Drives the "show inactive managers" toggle on the rivalry grid: managers
    # who have left the league default to hidden so the matrix stays readable.
    is_active: bool = True


class RivalryMatrix(BaseModel):
    owners: list[RivalryOwner]
    cells: list[RivalryCell]
    aggregation_note: AggregationNote | None = None


class RivalryInsights(BaseModel):
    """Bundle behind the insight bands on ``/rivalries``.

    Each band is its own availability-tagged object carrying rich, deep-linkable
    context (matchup_id, owner refs, heat components, …), so the model stays
    extra-permissive rather than enumerating a class per band. The frontend reads
    each band's ``available`` first, then its rows.
    """

    model_config = ConfigDict(extra="allow")

    records: dict[str, Any]
    streaks: dict[str, Any]
    intensity: dict[str, Any]
    nemeses: dict[str, Any]
    playoffs: dict[str, Any]
    aggregation_note: AggregationNote | None = None


# ---------------------------------------------------------------------------
# Records book
# ---------------------------------------------------------------------------


class RecordsBook(BaseModel):
    """Heterogeneous superlatives; each value is an availability-tagged object.

    Kept extra-permissive so each record can carry its own context fields
    (matchup_id, player_id, owner_name, …) for deep-linking without a model per
    record. The frontend reads ``available`` first, then the value/context.
    """

    model_config = ConfigDict(extra="allow")

    scored_era: list[int]
    # Distinct scoring eras across played seasons; each season-scoped record carries its
    # ``scoring_era``. The SPA shows era chips only when > 1.
    scoring_era_count: int = 0
    aggregation_note: AggregationNote | None = None


class ChampionshipEntry(BaseModel):
    season_year: int
    champion: TeamRef | None = None
    runner_up: TeamRef | None = None
    last_place: TeamRef | None = None
    # The Sacko (toilet-bowl loser) — derived where the bracket distinguishes it,
    # else the recorded last-place team (see ``SackoRef.source``).
    sacko: SackoRef | None = None


class ChampionshipHistory(BaseModel):
    seasons: list[ChampionshipEntry]


# ---------------------------------------------------------------------------
# Draft
# ---------------------------------------------------------------------------


class ImpactComponents(BaseModel):
    """How a pick's composite ``impact`` was built, so the UI (and the user
    tuning the weights) can read the number rather than trust it blindly."""

    base_value: float  # the honest per-slot value the composite scales
    normalized_value: float | None  # within-position standardized value; null when ineligible
    position_mean: float
    position_stddev: float
    weighted_eligible: bool
    weighted_reason: str | None = None
    cost_weight: float  # draft-capital curve (early bust / late steal weigh more)
    opportunity_weight: float  # bust carry amplification (active bench > IR); 1.0 otherwise
    bench_weeks: int  # distinct weeks carried in an active bench slot
    ir_weeks: int  # distinct weeks stashed on IR / reserve
    opportunity_available: bool  # False when roster history was missing (weight defaulted to 1.0)


class ImpactWeights(BaseModel):
    """The tunable weights behind the impact composite, echoed for transparency."""

    cost_floor: float
    cost_curve: float
    opp_bench_weight: float
    opp_ir_weight: float


class DraftPick(BaseModel):
    overall: int
    round: int
    pick_in_round: int
    team_id: int
    team_name: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None
    player_id: int
    player_name: str | None = None
    position: str | None = None
    nfl_team: str | None = None  # season-correct NFL team (e.g. 2015 reads "OAK")
    season_year: int | None = None
    season_points: float | None = None  # null when no scored rows; 0.0 for a genuine non-play
    value: float | None = None  # season_points - expected-at-slot; null when uncomputable
    # Composite "draft impact" = position-normalized value scaled by draft cost
    # and carry opportunity cost. Null for gaps and positions outside QB/RB/WR/TE.
    # Components travel alongside so the weighting is legible.
    impact: float | None = None
    impact_components: ImpactComponents | None = None
    available: bool = True
    reason: str | None = None
    # When the player was drafted but never played all season (season-long
    # injury / IR), season_points is a real 0.0 and zero_reason explains the
    # zero so the UI annotates it instead of hiding it as a gap.
    zero_reason: str | None = None
    zero_detail: str | None = None
    # --- Market axis (ADP): independent of the scoring fields above. ---
    # Blended consensus ADP and where the league drafted relative to it.
    adp: float | None = None
    adp_sources: list[str] = []  # which sources contributed to the blend
    adp_source_spread: float | None = None  # max-min across sources; high = market split
    adp_format: str | None = None  # format actually used (full_ppr / half_ppr / standard)
    adp_format_fallback: bool = False  # True when the league's target format was unavailable
    adp_delta: float | None = None  # overall - adp; positive = value/bargain, negative = reach
    market_label: str | None = None  # "value" | "reach" | "on_market"
    adp_available: bool = False
    adp_reason: str | None = None  # "no_market_data" | "adp_not_captured" when adp is null


class DraftRound(BaseModel):
    round: int
    picks: list[DraftPick]


class AdpCoverage(BaseModel):
    # Season-level ADP coverage. ``limited`` when the season blended without FFC
    # (the only draft-week-snapshot source), so reach/value reads are softer.
    limited: bool
    sources: list[str]
    note: str | None = None


class DraftBoard(BaseModel):
    season_id: int
    season_year: int
    available: bool
    reason: str | None = None
    num_teams: int | None = None
    rounds: list[DraftRound]
    adp_coverage: AdpCoverage
    # snake / auction when the platform stores it (Sleeper); null for legacy seasons.
    draft_type: str | None = None


class DraftValue(BaseModel):
    season_id: int
    season_year: int
    available: bool
    reason: str | None = None
    definition: str
    slot_window: int
    impact_definition: str
    weights: ImpactWeights
    picks: list[DraftPick]
    steals: list[DraftPick]  # ranked by composite impact (descending)
    busts: list[DraftPick]  # ranked by composite impact (ascending)
    points_steals: list[DraftPick]  # ranked by raw points-over-expectation
    points_busts: list[DraftPick]  # ranked by raw points-under-expectation
    # Market axis (ADP): reaches drafted earlier than consensus, values later.
    adp_definition: str
    adp_weights: dict[str, float]
    adp_coverage: AdpCoverage
    reaches: list[DraftPick]  # most-negative adp_delta first (biggest reaches)
    values: list[DraftPick]  # most-positive adp_delta first (biggest bargains)
    leaderboard_limit: int


class DraftTendencyPosition(BaseModel):
    position: str
    n: int
    mean_delta: float


class DraftManagerTendency(BaseModel):
    owner_id: int
    owner_name: str | None = None
    team_name: str | None = None
    qualified: bool
    n_picks_with_adp: int
    mean_delta: float  # positive = tends to find value, negative = tends to reach
    reach_rate: float
    value_rate: float
    discipline: float  # mean |delta| — lower = sticks closer to the board
    by_position: list[DraftTendencyPosition]
    sufficient: bool  # n_picks_with_adp >= min_picks


class DraftTendencies(BaseModel):
    available: bool
    reason: str | None = None
    definition: str
    min_picks: int
    weights: dict[str, float]
    managers: list[DraftManagerTendency]


class DraftRecords(BaseModel):
    available: bool
    reason: str | None = None
    definition: str
    best_picks: list[DraftPick]
    worst_picks: list[DraftPick]


# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------


class PlayerIndexRow(BaseModel):
    """One row of the player index, enriched so relevance is legible without the
    SPA doing any joins. Public index rows are always league-relevant, so
    ``first/last_rostered_season`` should be present for normal data."""

    player_id: int
    name_full: str
    position: str | None = None
    nfl_team: str | None = None
    first_rostered_season: int | None = None
    last_rostered_season: int | None = None


class PlayerIndex(BaseModel):
    players: list[PlayerIndexRow]
    limit: int
    offset: int


class ScoringWeek(BaseModel):
    week: int
    points: float | None = None
    breakdown: dict[str, Any] = {}
    zero_reason: str | None = None
    zero_detail: str | None = None


class PlayerScoring(BaseModel):
    player_id: int
    season_year: int
    available: bool
    total_points: float | None = None
    reason: str | None = None
    weeks: list[ScoringWeek]


class OwnershipSpan(BaseModel):
    """A contiguous tenure on one team within a season — consecutive weekly
    roster rows collapsed so a season-long hold reads as one span, not ~17."""

    team_id: int
    team_name: str | None = None
    owner_id: int
    owner_name: str | None = None
    season_year: int
    week_start: int
    week_end: int
    weeks: int
    acquisition_type: str | None = None


class PlayerOwnership(BaseModel):
    player_id: int
    first_rostered_season: int | None = None
    last_rostered_season: int | None = None
    events: list[OwnershipSpan]


class AvailabilityWeek(BaseModel):
    week: int
    status: str
    owning_team_id: int | None = None
    is_pre_kickoff_snapshot: bool


class PlayerAvailability(BaseModel):
    player_id: int
    season_year: int
    available: bool
    reason: str | None = None
    weeks: list[AvailabilityWeek]


class PlayerInsightWeek(BaseModel):
    season_year: int
    week: int
    points: float


class PlayerInsightSeason(BaseModel):
    season_year: int
    points: float


class PlayerRosterSpan(BaseModel):
    first_rostered_season: int | None = None
    last_rostered_season: int | None = None


class PlayerInsightOwner(BaseModel):
    owner_id: int
    display_name: str | None = None
    weeks: int


class PlayerInsights(BaseModel):
    player_id: int
    available: bool
    reason: str | None = None
    best_week: PlayerInsightWeek | None = None
    best_season: PlayerInsightSeason | None = None
    league_roster_span: PlayerRosterSpan
    most_rostered_by: PlayerInsightOwner | None = None


class TopScorers(BaseModel):
    season_year: int
    week: int | None = None
    position: str | None = None
    scorers: list[TopScorer]


class SeasonTotals(BaseModel):
    season_year: int
    position: str | None = None
    totals: list[SeasonTotal]


# ---------------------------------------------------------------------------
# Matchups & box scores
# ---------------------------------------------------------------------------


class EnteringRecord(BaseModel):
    """A team's regular-season W-L-T entering a given week of the season."""

    wins: int = 0
    losses: int = 0
    ties: int = 0


class GameTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_name: str | None = None
    score: float | None = None
    is_winner: bool = False
    # True on the toilet-bowl loser — the season's Sacko (💩). Only set on that game.
    is_sacko: bool = False
    entering_record: EnteringRecord | None = None


class MatchupFlag(BaseModel):
    """A superlative about a game — what made it memorable, not bare margin.
    Computed in ``analytics/matchup_flags.py``; the SPA only renders it.
    ``team_id`` is set for one-sided flags (e.g. ``season_high``, ``upset``);
    ``tone`` is a color hint (``win`` | ``loss`` | ``accent`` | ``warn`` |
    ``muted``); ``detail`` is tooltip copy."""

    kind: str
    label: str
    tone: str
    team_id: int | None = None
    detail: str | None = None


class GameCard(BaseModel):
    """One game, folded back from Phase 1's two perspective rows. ``matchup_id``
    deep-links to the box score. ``margin`` drives the inline signed indicator;
    ``flags`` are the superlatives (empty when the game has no scores yet)."""

    matchup_id: int
    is_playoff: bool = False
    # Postseason tier from the shared bracket classifier: "championship" | "playoff"
    # | "consolation" | null (regular season / indistinguishable). ``game_label`` is
    # the round/place label ("Championship", "Toilet Bowl", …) where known.
    bracket_tier: str | None = None
    game_label: str | None = None
    # An unfinished week (Sleeper, not yet finalized): a pairing "awaiting final", unscored.
    # Scores, margin and winner are null, never live values.
    pending: bool = False
    team_a: GameTeam | None = None
    team_b: GameTeam | None = None
    margin: float | None = None
    flags: list[MatchupFlag] = []
    winner_team_id: int | None = None


class WeekMatchups(BaseModel):
    season_id: int
    season_year: int
    week: int
    is_scored: bool
    # True when this week is unfinished (every game is a pending pairing).
    pending: bool = False
    games: list[GameCard]


class HamlinComponent(BaseModel):
    """One scored component of a 2022 wk17 no-contest substitute."""

    points: float | None = None
    raw_stats: dict[str, Any] = {}


class HamlinSubstitute(BaseModel):
    """Per-player provenance for the 2022 Week-17 Bills@Bengals no-contest.

    The league counted ``wk17_partial + wk19`` (Week 18 skipped). Present only on
    affected 2022-wk17 slots; its presence drives the box-score substitution
    badge and resolution banner.
    """

    basis: str | None = None
    league_points: float | None = None
    wk17_partial: HamlinComponent | None = None
    wk19: HamlinComponent | None = None


class BoxPlayer(BaseModel):
    roster_slot: str | None = None
    # "bench_or_reserve": a Sleeper week with no archived IR list, so BN may be a reserve slot.
    slot_note: str | None = None
    player_id: int
    player_name: str | None = None
    position: str | None = None
    nfl_opponent: str | None = None
    nfl_game_status: str | None = None
    roster_status: str | None = None
    roster_status_label: str | None = None
    reserve_eligibility_status: str | None = None
    league_points: float | None = None  # null (not 0) when unscored — see ``reason``
    is_starter: bool
    breakdown: dict[str, Any] = {}
    projection: float | None = None
    # Where ``projection`` came from: ``"sleeper"``, or ``"espn"`` when the
    # Phase 1 ESPN gap-fill covered a player-week Sleeper never projected.
    projection_source: str | None = None
    projection_delta: float | None = None
    projection_available: bool = True
    projection_reason: str | None = None
    team_point_share: float | None = None
    lineup_value: str | None = None
    available: bool = True
    reason: str | None = None
    # Context for a *0.0* league result (null otherwise). "bye" / "did_not_play"
    # are status reasons (the player did not play); a plain played-and-scored-0
    # carries no reason; "unexpected" flags a 0 that does not cleanly fit, with an
    # attempted explanation in ``zero_detail``.
    zero_reason: str | None = None  # "bye" | "did_not_play" | "unexpected" | null
    zero_detail: str | None = None  # human-readable note, mainly for "unexpected"
    context_label: str | None = None  # concise UI flag: "DNP" | "Out" | "RES + pts" | etc.
    context_detail: str | None = None  # tooltip / row detail explaining the flag
    # Set only for a 2022 wk17 no-contest substitute (Hamlin): the wk17-partial +
    # wk19 split behind ``league_points``. Drives the "Wk17+19" badge.
    hamlin_substitute: HamlinSubstitute | None = None
    injury_status: str | None = None  # e.g. "Out" | "Doubtful" | "Questionable"
    injury_body_part: str | None = None  # e.g. "Knee" | "Hamstring"
    injury_secondary: str | None = None  # secondary body part, non-injury notes dropped
    injury_practice_status: str | None = None  # short practice code: "DNP" | "Ltd" | "Full" | "Out"
    # D7: which source the designation came from: "nflverse" (the week's official report) or
    # "sleeper" (the weekly snapshot before kickoff, a fallback); null when there is none.
    injury_source: str | None = None
    injury_as_of: date | None = None  # the Sleeper snapshot date; null for nflverse


class BoxTeam(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_name: str | None = None
    total_score: float | None = None  # authoritative team total from Phase 1
    starter_points: float  # sum of scored starters (drives points-left)
    bench_points: float
    optimal_total: float
    points_left_on_bench: float
    beat_projection_by: float | None = None
    # True when this side's whole week is a reconstructed roster-audit snapshot
    # (not a live weekly capture): roster→team attribution and slots are
    # approximate. Per-player DATA drift badges are suppressed in this case in
    # favor of the single ``roster_reconstructed_note`` caveat.
    roster_reconstructed: bool = False
    roster_reconstructed_note: str | None = None
    # Of the ``slot_note`` rows, those whom the week's Sleeper status snapshot lists as IR.
    # None = no flagged rows or no snapshot for them (the generic hint stands); [] = none IR.
    bench_or_reserve_ir: list[str] | None = None
    lineup: list[BoxPlayer]


class CommissionerOverride(BaseModel):
    official: float
    custom: float


class BoxScore(BaseModel):
    matchup_id: int
    season_year: int | None = None
    week: int
    available: bool
    reason: str | None = None
    is_playoff: bool = False
    # Postseason tier / label from the shared bracket classifier (see GameCard).
    bracket_tier: str | None = None
    game_label: str | None = None
    # Whether this (season, week) has real projection data — drives a single
    # top-level note rather than a per-player gap. ``projection_reason`` carries
    # the machine code (e.g. ``projections_not_captured``) for the UI copy.
    projections_available: bool = True
    projection_reason: str | None = None
    # Matchup-level banner for the 2022 Week-17 Hamlin no-contest resolution,
    # shown when any slot on either side carries a substitution. Null otherwise.
    resolution_note: str | None = None
    # Where official player points come from: "nfl_com" | "sleeper" (the UI maps it to a
    # label via lib/platform.ts).
    official_points_source: str | None = None
    # Set when the commissioner awarded a score: Sleeper's computed total vs the awarded one.
    # Each side's ``total_score`` stays the league score (the awarded one).
    commissioner_override: CommissionerOverride | None = None
    home: BoxTeam | None = None
    away: BoxTeam | None = None
    winner_team_id: int | None = None
    margin: float | None = None
    flags: list[MatchupFlag] = []


# ---------------------------------------------------------------------------
# Team page
# ---------------------------------------------------------------------------


class TeamOverview(BaseModel):
    team_id: int
    team_name: str | None = None
    season_id: int
    season_year: int
    owner_id: int
    owner_name: str | None = None
    rank: int | None = None
    rank_basis: str  # "final_rank" | "computed"
    wins: int
    losses: int
    ties: int
    points_for: float
    points_against: float
    final_rank: int | None = None
    made_playoffs: bool | None = None
    is_champion: bool
    # True when this team was the season's Sacko (toilet-bowl loser) — the 💩.
    is_sacko: bool = False
    is_scored: bool


class TeamRosterPlayer(BaseModel):
    player_id: int
    player_name: str | None = None
    position: str | None = None
    nfl_team: str | None = None
    roster_slot: str | None = None
    # "bench_or_reserve": a Sleeper week with no archived IR list, so BN may be a reserve slot.
    slot_note: str | None = None
    is_starter: bool
    # A placeholder for an open roster spot at week-end (a player was dropped and
    # not replaced). Padded up to the team-season's usual roster size so the slot
    # reads as empty/dashed rather than vanishing. All other fields are null.
    is_empty: bool = False
    league_points: float | None = None  # null (not 0) for unscored slots/seasons
    zero_reason: str | None = None  # "bye" | "did_not_play" | "unexpected" | null
    zero_detail: str | None = None
    context_label: str | None = None
    context_detail: str | None = None
    acquisition_type: str | None = None
    acquisition_week: int | None = None
    injury_status: str | None = None  # e.g. "Out" | "Doubtful" | "Questionable"
    injury_body_part: str | None = None  # e.g. "Knee" | "Hamstring"
    injury_secondary: str | None = None  # secondary body part, non-injury notes dropped
    injury_practice_status: str | None = None  # short practice code: "DNP" | "Ltd" | "Full" | "Out"
    # D7: which source the designation came from: "nflverse" (the week's official report) or
    # "sleeper" (the weekly snapshot before kickoff, a fallback); null when there is none.
    injury_source: str | None = None
    injury_as_of: date | None = None  # the Sleeper snapshot date; null for nflverse


class TeamRosterOut(BaseModel):
    team_id: int
    season_year: int
    week: int
    weeks_available: list[int]
    is_scored: bool
    # The displayed week is unfinished: the roster shows, per-player points are null.
    week_pending: bool = False
    # True when the displayed week's whole roster is a reconstructed audit
    # snapshot (not a live weekly capture): per-player attribution/slots are
    # approximate. Shown as one caveat banner, mirroring the box score.
    roster_reconstructed: bool = False
    roster_reconstructed_note: str | None = None
    players: list[TeamRosterPlayer]


class ScheduleGame(BaseModel):
    matchup_id: int
    week: int
    is_playoff: bool = False
    opponent_team_id: int | None = None
    opponent_team_name: str | None = None
    opponent_owner_name: str | None = None
    team_score: float | None = None
    opponent_score: float | None = None
    result: str | None = None  # W / L / T
    margin: float | None = None
    # An unfinished week ("awaiting final"): scores, result and margin are null.
    pending: bool = False


class TeamSchedule(BaseModel):
    team_id: int
    season_year: int
    games: list[ScheduleGame]


class ScoringTrendPoint(BaseModel):
    week: int
    team_score: float | None = None
    league_avg: float | None = None
    is_playoff: bool = False


class TeamScoringTrend(BaseModel):
    team_id: int
    season_year: int
    is_scored: bool
    points: list[ScoringTrendPoint]


class TradeAssets(BaseModel):
    picks_in: list[dict[str, Any]] = []
    picks_out: list[dict[str, Any]] = []
    faab_in: float = 0
    faab_out: float = 0


class TeamTransaction(BaseModel):
    transaction_id: int
    transaction_type: str
    executed_at: str | None = None
    effective_week: int | None = None
    player_id: int | None = None
    player_name: str | None = None
    direction: str | None = None
    waiver_priority_used: int | None = None
    faab_bid: float | None = None
    counterpart_team_id: int | None = None
    counterpart_team_name: str | None = None
    notes: str | None = None
    extra_data: dict[str, Any] | None = None
    # Sleeper: "complete" / "failed" (lost claims are left out of this list); legacy: null.
    status: str | None = None
    # The pick/FAAB side of a trade (a player-less leg); null for any player row.
    trade_assets: TradeAssets | None = None


class MarketTeamRef(BaseModel):
    team_id: int
    team_name: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None


class MarketPlayerRef(BaseModel):
    player_id: int
    player_name: str | None = None
    position: str | None = None


class TeamTrade(BaseModel):
    """One trade from this team's side, with every asset (Sleeper D6)."""

    executed_at: str | None = None
    week: int | None = None
    counterpart_team_id: int | None = None
    counterpart_team_name: str | None = None
    players_in: list[MarketPlayerRef] = []
    players_out: list[MarketPlayerRef] = []
    picks_in: list[dict[str, Any]] = []
    picks_out: list[dict[str, Any]] = []
    faab_in: float = 0
    faab_out: float = 0


class FailedBid(BaseModel):
    """A lost FAAB claim; ``winner`` / ``winning_bid`` when another team got the player."""

    week: int | None = None
    player: MarketPlayerRef | None = None
    bid: float | None = None
    failure_reason: str | None = None
    winner: MarketTeamRef | None = None
    winning_bid: float | None = None


class TeamTransactions(BaseModel):
    team_id: int
    season_year: int
    transactions: list[TeamTransaction]
    # Grouped trades with all assets; the per-leg rows above are unchanged (D6).
    trades: list[TeamTrade] = []
    # Lost claims where the platform records them; see ``failed_bids_capability`` otherwise.
    failed_bids: list[FailedBid] = []
    failed_bids_capability: Capability | None = None


class FaabMarketTeam(BaseModel):
    team: MarketTeamRef
    spent: float
    pct_of_budget: float | None = None
    winning_bids: int
    # None where the platform doesn't record lost bids (a gap, never 0).
    failed_bids: int | None = None
    largest_bid: float | None = None


class FaabTopBid(BaseModel):
    week: int | None = None
    team: MarketTeamRef
    player: MarketPlayerRef | None = None
    bid: float | None = None


class BidWarBid(BaseModel):
    team: MarketTeamRef
    bid: float | None = None
    won: bool
    failure_reason: str | None = None


class BidWar(BaseModel):
    week: int
    player: MarketPlayerRef | None = None
    winner: MarketTeamRef | None = None
    winning_bid: float | None = None
    margin: float | None = None
    bids: list[BidWarBid]


class SeasonFaabMarket(BaseModel):
    season_id: int
    season_year: int
    # False for a waiver-priority (pre-FAAB) season: not applicable, not a gap.
    is_faab_era: bool
    budget: float | None = None
    teams: list[FaabMarketTeam] = []
    top_bids: list[FaabTopBid] = []
    bid_wars: list[BidWar] = []
    failed_bids_capability: Capability | None = None


class PickOwner(BaseModel):
    owner_id: int
    owner_name: str | None = None


class TradedPickRow(BaseModel):
    pick_season: int
    round: int
    original_owner: PickOwner | None = None
    current_owner: PickOwner | None = None
    previous_owner: PickOwner | None = None


class PickLedger(BaseModel):
    """Traded future picks. ``available`` False = no season records them (``reason`` = the
    capability key); on Sleeper an empty list is a real answer."""

    available: bool
    reason: str | None = None
    picks: list[TradedPickRow] = []


class TeamFaabWeek(BaseModel):
    week: int
    spent: float  # FAAB spent this week (a genuine 0 is allowed)
    cumulative_spent: float
    budget: float  # budget available through this week (base + credits to date)
    remaining: float
    adjustment: float | None = None  # mid-season budget credit applied this week
    note: str | None = None


class TeamFaabBudget(BaseModel):
    team_id: int
    season_year: int
    is_faab_era: bool  # False for pre-FAAB (waiver-priority) seasons — not a gap
    available: bool
    season_budget: float | None = None  # base season budget when FAAB-era
    total_spent: float | None = None
    final_remaining: float | None = None
    weeks: list[TeamFaabWeek] = []


class RosterMove(BaseModel):
    week: int
    player_id: int
    player_name: str | None = None
    position: str | None = None
    action: str  # "add" | "drop" | "retain"


class TeamRosterMoves(BaseModel):
    team_id: int
    season_year: int
    is_scored: bool  # informational; moves are NOT gated on it
    available: bool  # False when <2 distinct roster snapshot weeks
    roster_weeks: list[int]  # authoritative weeks used for the diff (audit weeks excluded)
    # Weeks dropped from the diff because their whole roster is a reconstructed
    # audit snapshot (non-authoritative); excluded to avoid fabricated churn.
    reconstructed_weeks: list[int] = []
    moves: list[RosterMove]


# ---------------------------------------------------------------------------
# Global search (typeahead across owners, seasons, and players)
# ---------------------------------------------------------------------------


class SearchHit(BaseModel):
    type: str  # "owner" | "season" | "player"
    id: int
    label: str
    sublabel: str | None = None
    href: str


class SearchResults(BaseModel):
    query: str
    hits: list[SearchHit]


class CurrentSeason(BaseModel):
    """The in-progress season at a glance (Sleeper D3). ``available: false`` with reason
    ``no_current_season`` off-season (never a fake week). ``latest_results`` are the last
    finalized week's games; ``pending_pairings`` are the unfinished week's games, unscored."""

    available: bool
    reason: str | None = None
    season_id: int | None = None
    season_year: int | None = None
    platform: str | None = None
    platform_label: str | None = None
    regular_season_weeks: int | None = None
    last_finalized_week: int | None = None
    pending_week: int | None = None
    latest_results: list[GameCard] = []
    pending_pairings: list[GameCard] = []
    standings_top: list[StandingRow] = []


# ---------------------------------------------------------------------------
# Player status timeline (Sleeper D7)
# ---------------------------------------------------------------------------


class StatusEntry(BaseModel):
    """One status reading: an nflverse weekly report or a Sleeper snapshot."""

    source: str  # "nflverse" | "sleeper"
    as_of: date | None = None  # the snapshot date (Sleeper); null for nflverse
    injury_status: str | None = None  # Questionable | Doubtful | Out (| Probable, pre-2016)
    injury_body_part: str | None = None
    injury_secondary: str | None = None
    injury_practice_status: str | None = None  # "Full" | "Ltd" | "DNP" | "Out"
    roster_status: str | None = None  # Sleeper IR / PUP / Sus / NA / ... (never a badge)
    depth_chart: str | None = None  # "WR2"
    nfl_team: str | None = None


class StatusWeek(BaseModel):
    week: int
    kickoff_date: date
    # null + null gap = not on that week's report (the report lists designated players only)
    game_report: StatusEntry | None = None
    game_report_gap: str | None = None  # "reports_not_loaded"
    snapshot: StatusEntry | None = None
    snapshot_gap: str | None = None  # "stale_or_missing_snapshot" (Sleeper seasons only)


class PlayerStatusTimeline(BaseModel):
    player_id: int
    season_year: int
    platform: str | None = None
    platform_label: str | None = None
    available: bool
    reason: str | None = None  # "season_not_played"
    has_snapshots: bool  # true on Sleeper seasons: the snapshot column exists
    snapshot_capability: Capability | None = None
    is_provisional: bool  # season in progress: subject to change
    latest: StatusEntry | None = None  # newest snapshot (7-day rule) of an in-progress season
    weeks: list[StatusWeek] = []
