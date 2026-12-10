# 05 — API Contract (the analytics BFF)

The frontend consumes Phase 2 through this HTTP API and **nothing else**. Like Phase 1, the
contract is canonical: the BFF must implement these; the frontend must not depend on anything
outside this list. The frontend's TypeScript types are generated from this API's OpenAPI
document, so the contract is enforced at build time.

## Conventions (inherited from Phase 1, kept identical)

- Base URL: `http://127.0.0.1:8800` (configurable via `DASHBOARD_HOST` / `DASHBOARD_PORT`).
- All endpoints are **GET** (read-only).
- Every success response is an envelope: `{"data": ..., "meta": {...}}`.
- `meta` carries `last_updated` (ISO timestamp of underlying data), `source`,
  `pipeline_run_id` — sourced from Phase 1's latest pipeline run.
- Errors: `{"error": "...", "detail": "...", "status": 4xx}` (same shape as Phase 1).
- Pagination: offset/limit, default 50, max 500.
- Versioned under `/v1`. OpenAPI at `/openapi.json`, docs at `/docs`.
- **Data-gap marker:** where a metric is unavailable for the requested scope, the endpoint
  returns `200` with `data` containing an explicit `{"available": false, "reason": "..."}`
  object (or per-row `available` flags) rather than zeros or a 404. This is how the
  "honest about gaps" requirement (N2.2) is enforced at the contract level.

> Phase 2 endpoints are **additive** to Phase 1's. Where a view needs only a plain Phase 1
> fact (e.g. raw player metadata), the BFF may re-expose it under `/v1` for a single frontend
> surface, but it computes nothing new for those — it reuses the repository read.

## Endpoints

### Health / meta

| Endpoint | Description |
|----------|-------------|
| `GET /health` | `{"status":"ok"}` liveness |
| `GET /v1/meta` | Data freshness: latest pipeline run, per-source health, coverage summary (which seasons are scored, whether reconstruction is complete) — powers the "data as of" indicator and gap banners. Sleeper D1 adds `platform_eras` (`[{platform, label, start_year, end_year}]`, every season with a platform, played or not), `current_season_id` and `current_week` |
| `GET /v1/meta/capabilities` | Sleeper D1: seasons by capabilities (`{keys, seasons: [{season_id, season_year, platform, platform_label, cells: {key: {state, note}}}]}`) for About. States mirror upstream `season_capabilities`; `not_used` has no note and renders nothing |

**Sleeper D1, additive fields.** `SeasonListItem` (`/v1/seasons`), `SeasonSummary`
(`/v1/seasons/{id}`) and `LeagueTimelineSeason` (`/v1/league/timeline`) carry `platform`,
`platform_label` and `capabilities`. Other per-season endpoints don't repeat them; the SPA reads
them once through `SeasonContext`. `CoverageMatrix` gains `season_platforms` and `capabilities`
(by year). `LeagueEraChange` gains `platform_changed`, and the switch is a detail with
`category: "platform"` ("Moved to Sleeper"), shown even before that season has games.
`ManagerIdentity` gains `platform_accounts` (`platform`, `label`, `first_season`, `last_season`;
never usernames or user ids).

### Home / command center

> **No `/v1/home` composite endpoint.** The landing view is composed **client-side** from the
> standings, records, top-scorers, and season/championship endpoints below (the SPA does
> orchestration, not math). This
> replaced the originally-planned single composite; see `04_ANALYTICS_MODEL.md` §"League
> command center" and `07_PAGES_AND_VIEWS.md`.

### Seasons & standings

| Endpoint | Description |
|----------|-------------|
| `GET /v1/seasons` | All seasons with status, champion, scored/availability coverage flags |
| `GET /v1/seasons/{season_id}` | Season summary: champion, runner-up, last place, week counts |
| `GET /v1/seasons/{season_id}/standings?through_week={n}` | Standings (current or as-of week n), with streaks; carries `rank_basis` + `tiebreak_caveat` |
| `GET /v1/seasons/{season_id}/standings/insights?through_week={n}` | Schedule-luck insight: all-play win pct, expected wins, luck delta, PF rank |
| `GET /v1/seasons/{season_id}/standings/timeline` | Rank (and points-for) per team per week — for the standings-over-time chart |
| `GET /v1/seasons/{season_id}/conferences?through_week={n}` | 2010–2019 weekly division tables. Carries `through_week`, `regular_season_weeks`, source-backed `overall_rank`/`conference_rank`, exact `division_wins/losses/ties`, and `mapping_issues`; 2020+ returns `available:false` / `no_conferences_this_season` |
| `GET /v1/seasons/{season_id}/power?through_week={n}` | Power ranking + components + weights per team, including all-play win pct |
| `GET /v1/seasons/{season_id}/power/timeline` | Power score per team per week |
| `GET /v1/seasons/{season_id}/bracket` | Caveated post-regular-season matchup groups by week; returns `available:false` / `bracket_unavailable` when no postseason rows exist, and labels consolation only when source flags distinguish it |

### Matchups & box scores

| Endpoint | Description |
|----------|-------------|
| `GET /v1/seasons/{season_id}/weeks/{week}/matchups` | All matchups for a week with scores + win/loss. Each game card carries `margin`, a `flags` list of superlative `MatchupFlag`s (`blowout`/`nailbiter`/`season_high`/`dud`/`shootout`/`cold_snap`/`tough_luck`/`upset`/`monster_game` — see `analytics/matchup_flags.py`), and each side a `entering_record` `{wins,losses,ties}` (regular-season record before that week) |
| `GET /v1/matchups/{matchup_id}/box-score` | Both lineups, per-player points + breakdown (DST included), bench points, optimal-lineup + points-left-on-bench, projection-vs-actual, team point share, lineup-value labels; a genuinely-missing DEF row flagged. Also carries the same `margin` + `flags` as the game card so the box score and grid agree |

### Teams

| Endpoint | Description |
|----------|-------------|
| `GET /v1/teams/{team_id}` | Team season summary (record, rank, owner) |
| `GET /v1/teams/{team_id}/roster?week={n}` | Roster snapshot for a week |
| `GET /v1/teams/{team_id}/schedule` | Week-by-week results for the team's season |
| `GET /v1/teams/{team_id}/scoring-trend` | Points per week vs league average — for the chart |
| `GET /v1/teams/{team_id}/transactions` | Exact recorded transaction log involving the team that season, including dates, type, direction, waiver priority, nullable FAAB, notes, and slot-change `extra_data` |
| `GET /v1/teams/{team_id}/roster-moves` | Derived roster-diff fallback: add/drop/retain from week-over-week roster diffs (`available:false` when <2 snapshots) |
| `GET /v1/teams/{team_id}/avatar` | **Binary** (not JSON): streams the team's season logo from Phase 1's on-disk asset store with an immutable cache header. 404s (never errors) when the team is unknown, has no avatar, the store is unconfigured, or the bytes are missing — the SPA's `Chip` falls back to a monogram. The frontend builds the URL from `team_id` (`teamAvatarUrl`); no JSON field carries it, so it is excluded from the OpenAPI schema. Owner/manager photos are **not** served — 0 source rows (a true source gap). |

### Owners / managers

| Endpoint | Description |
|----------|-------------|
| `GET /v1/owners` | All managers with quick career line (record, championships) |
| `GET /v1/owners/{owner_id}` | Career aggregate + trophy case + consistency insight |
| `GET /v1/owners/{owner_id}/seasons` | Season-by-season record table. Each row carries a derived `result` (`"Champion"`/`"Runner-up"`/`"3rd place"`/`"Nth"`, `null` when rank-less) and a data-derived `made_playoffs` (`true`/`false`/`null`) |
| `GET /v1/owners/{owner_id}/trajectory` | Finish/points per season — for the chart |
| `GET /v1/owners/{owner_id}/head-to-head/{other_owner_id}` | All-time pairwise record + superlatives |
| `GET /v1/owners/rivalry-matrix` | Full N×N win-pct matrix — for the heatmap |
| `GET /v1/rivalries/insights` | Five insight bands for the `/rivalries` page (see shape below) |

**`/v1/rivalries/insights` shape.** An `extra="allow"` bundle of five availability-tagged
bands; the frontend reads each band's `available` first. Owner refs carry `is_active` +
`prominence` (2/1/0) so the UI can dim/order departed managers in place.

- `records` — `closest_game` / `biggest_blowout` / `highest_scoring_duel` (pure all-time single
  games) plus **ranked lists** `most_played[]` and `dead_even[]` (top 5, prominent pairings
  first; `dead_even` is balance-first and `MIN_DEAD_EVEN_GAMES`-gated).
- `intensity` — heat leaderboard; rows carry `pair_tier` and sort prominent-first then by heat.
- `streaks` — `longest` (pure record) + `active[]` (prominence-ordered). Each streak carries
  `from_matchup_id` **and** `last_matchup_id` to deep-link a cross-season run start → end.
- `nemeses` — per active manager: `nemesis` / `favorite_victim` chosen among qualified
  opponents, with optional `nemesis_departed` / `favorite_victim_departed` secondaries.
- `playoffs` — postseason-only pairings with finals context.

### Records book

| Endpoint | Description |
|----------|-------------|
| `GET /v1/records` | The full records book: each superlative with value + deep-link context |
| `GET /v1/records/championships` | Championship history / dynasty timeline |

### Draft

| Endpoint | Description |
|----------|-------------|
| `GET /v1/seasons/{season_id}/draft` | Draft board, round-by-round, by team |
| `GET /v1/seasons/{season_id}/draft/value` | Pick-value analysis (steals/busts) for the season |
| `GET /v1/records/draft` | Best/worst draft picks ever |

### Players

| Endpoint | Description |
|----------|-------------|
| `GET /v1/players?name=&position=&nfl_team=&active=&limit=&offset=` | Searchable league-relevant index (ever-rostered players only; no public `scope=all` or `has_scored` field) |
| `GET /v1/players/{player_id}` | Metadata + cross-platform IDs |
| `GET /v1/players/{player_id}/insights` | Best week/best season/league roster-span/most-rostered-by summary |
| `GET /v1/players/{player_id}/scoring?season={y}` | Weekly scoring history (raw + league points) for the chart |
| `GET /v1/players/{player_id}/ownership` | Ownership timeline within the league |
| `GET /v1/players/{player_id}/availability?season={y}` | Per-week availability (current season; gap-marked otherwise) |
| `GET /v1/stats/top-scorers?season={y}&week={w}&position={p}&limit={n}` | Top scorers |
| `GET /v1/stats/season-totals?season={y}&position={p}` | Season totals by position |

### Global search

| Endpoint | Description |
|----------|-------------|
| `GET /v1/search?q={query}` | Typeahead across owners, teams, players, seasons; returns typed hits with deep-link targets |

Hit shape is unchanged: `{type, id, label, sublabel, href}` (`SearchHit`). Match classes:

- **owner** → `/managers/{owner_id}` — display-name match.
- **team** → `/managers/{owner_id}` — a **fantasy team name** match. There is no
  standalone team page, so a team hit deep-links to the owner who held that name;
  a name reused across seasons collapses to its most-recent owner (one hit).
- **season** → `/standings` — year-text match (season context switches client-side).
- **player** → `/players/{player_id}` — **league-relevant only** (ever rostered); a
  never-rostered nflverse "ghost" never appears. Surfaced two ways: by name, and by
  **NFL-team token** — a city / nickname / abbreviation (e.g. `Vikings` / `Minnesota`
  / `MIN`, multi-team metros like `New York` → both franchises) expands into that
  team's players. The NFL team itself gets no standalone hit.

Hardening: SQL LIKE wildcards (`%` `_`), regex metacharacters, and `<script>`/SQL
injection strings are treated as inert literal data — re-filtered casefold (no
`re`) over parameterized reads, so they neither over-match nor inject.

## Sleeper era additions (D1–D7, release v0.5.0)

All additive: legacy payloads keep every key and value (golden parity, `tests/golden/`). Details live
in each plan (`docs/archive/sleeper-d*.md`).

| Endpoint / field | Milestone | What |
|------------------|-----------|------|
| `platform`, `platform_label`, `capabilities` on season-level payloads | D1 | where a season's data comes from + `{key: {state, note}}`; `not_used` renders nothing |
| `GET /v1/meta/capabilities`, `/v1/league/eras` platform entry | D1 | capability matrix for About; the platform change on the Timeline |
| `GET /v1/seasons/current` | D3 | the in-progress season, its last final week and the pending ("awaiting final") week; `no_current_season` gap when none |
| `week_pending`, `official_points_source`, `commissioner_override`, `slot_note` | D3 | box score / week matchups: unfinished week is unscored; points provenance; override note; bench-or-reserve hint |
| `aggregation_note`, `scoring_era`, `scoring_era_count`, `draft_type` | D4 | cross-season payloads say what they include; records/stories name the scoring era |
| `/v1/seasons/{id}/bracket` `source`, `is_provisional`, game `placement` / `week_pending` | D5 | official Sleeper brackets in the existing shape; legacy stays derived |
| Standings potential points, `division_source` | D5 | every era (+ Sleeper `ppts` cross-check) |
| Standings rows `seed` / `seed_range` / `playoff_status`; `playoff_field_size`, `playoff_bye_count`, `playoff_race_method` (`final`/`exact`/`bounds`), `playoff_race_provisional`, `playoff_race_phase` (`early`/`open`/`final`), `playoff_scenarios` (`PlayoffScenario`: `team_id`, `goal`, `shared`, `paths[{conditions, plausibility, long_shot}]`); bracket `BracketTeam`/`ByeTeam` `seed` | M3 | playoff race for the current view of Sleeper seasons (null on legacy / as-of views); bracket seeds only when they fit the bracket's structure |
| `GET /v1/seasons/{id}/faab-market` | D6 | spend, biggest bids, bid wars, lost bids |
| `GET /v1/league/picks`; team `trades` / `trade_assets`; failed bids | D6 | pick ledger; every asset of a trade |
| `GET /v1/players/{id}/status?season=` | D7 | week-by-week nflverse report + Sleeper snapshot as of kickoff (7-day cutoff; older = `stale_or_missing_snapshot`) |
| box/roster `injury_source`, `injury_as_of` | D7 | `nflverse` (official weekly report) first, `sleeper` snapshot fallback |

## Sample responses

### `GET /v1/owners/{owner_id}/head-to-head/{other_owner_id}`

```json
{
  "data": {
    "owner_a": { "owner_id": 3, "display_name": "Maverick" },
    "owner_b": { "owner_id": 7, "display_name": "Iceman" },
    "games_played": 22,
    "a_wins": 12, "b_wins": 9, "ties": 1,
    "a_win_pct": 0.545,
    "avg_margin_for_a": 4.8,
    "cumulative_margin_for_a": 105.6,
    "highest_scoring_meeting": {
      "season_year": 2021, "week": 9, "matchup_id": 612,
      "a_score": 141.2, "b_score": 138.7
    },
    "most_lopsided_meeting": {
      "season_year": 2019, "week": 3, "matchup_id": 408,
      "margin_for_a": 64.1
    },
    "closest_meeting": {
      "season_year": 2022, "week": 11, "matchup_id": 701,
      "margin_for_a": 0.4
    },
    "playoff_meetings": 3,
    "available": true
  },
  "meta": { "last_updated": "2025-11-19T08:00:14Z", "source": "reconstruct", "pipeline_run_id": 142 }
}
```

### `GET /v1/matchups/{matchup_id}/box-score` (gap-aware excerpt)

DST is scored end-to-end, so a DEF starter returns real `league_points` and a
defense `breakdown` like any other slot. A DEF starter whose scored row is
genuinely missing for that team/week still returns `"league_points": null,
"available": false, "reason": "team_defense_not_scored"` — never a fake 0.

```json
{
  "data": {
    "matchup_id": 712, "season_year": 2024, "week": 5, "is_playoff": false,
    "home": {
      "team_id": 47, "team_name": "The Couch GMs", "owner_name": "Maverick",
      "total_score": 124.82,
      "bench_points": 38.4,
      "optimal_total": 131.1,
      "points_left_on_bench": 6.28,
      "lineup": [
        {
          "roster_slot": "QB", "player_id": 882, "player_name": "Lamar Jackson",
          "league_points": 27.78, "is_starter": true,
          "breakdown": { "passing": 19.48, "rushing": 8.30, "bonus": 0.0 },
          "projection": 22.4, "projection_source": "sleeper", "available": true
        },
        {
          "roster_slot": "DEF", "player_id": 9001, "player_name": "Ravens D/ST",
          "league_points": 9.0, "is_starter": true,
          "breakdown": { "sacks": 3.0, "interceptions": 2.0, "points_allowed": 4.0 },
          "projection": null, "available": true
        }
      ]
    },
    "away": { "...": "same shape" },
    "winner_team_id": 47
  },
  "meta": { "...": "..." }
}
```

`projection_source` names where `projection` came from (`null` when there is none). A real
Sleeper projection always wins; `"espn"` appears only where Phase 1's ESPN gap-fill covered a
player-week Sleeper never projected (or left hollow), and the box score labels those rows.

### `GET /v1/meta` (coverage powering gap banners)

```json
{
  "data": {
    "latest_run": { "run_id": 142, "status": "success", "finished_at": "2025-11-19T08:00:14Z" },
    "coverage": {
      "seasons_present": [2010, 2011, "...", 2025],
      "seasons_scored": [2016, "...", 2025],
      "reconstruction_complete": true,
      "availability_current_season_only": true,
      "dst_scoring_complete": true
    }
  },
  "meta": { "...": "..." }
}
```

### League history endpoints

- `GET /v1/league/overview` — league span, counts, current era, and data caveats.
- `GET /v1/league/timeline` — season-by-season context. `league_size` is the active
  standings-backed team count, so inactive/artifact team rows are caveated in
  `changes.details` instead of shown as a league-size change.
- `GET /v1/league/eras` — derived era groups plus a material change log. Each change keeps
  compatibility booleans and a `details[]` list with `category`, `title`, `summary`,
  optional `before`/`after`, source, and certainty.
- `GET /v1/league/stories` and `GET /v1/league/managers` — backend-computed story cards and
  manager identity/team-name history.

## Error format (identical to Phase 1)

```json
{ "error": "service_unavailable", "detail": "No successful pipeline run yet", "status": 503 }
```

Common: `400 bad_request`, `404 not_found`, `503 service_unavailable` (pipeline never ran).

## What's NOT in this API

- No write endpoints. No pipeline control. No predictions/recommendations (Phase 3).
- No authentication (binds to localhost). No third-party calls.

## Versioning

First published version is `v1`. Breaking changes mount a `/v2` prefix alongside `/v1`. The
frontend client is regenerated from `/openapi.json` whenever the contract changes.
