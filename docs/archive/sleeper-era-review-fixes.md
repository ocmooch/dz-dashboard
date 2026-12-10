# Plan: Sleeper-era review fixes (2026-12-09)

Source of findings: `docs/reviews/2026-12-sleeper-era-review.md` (IDs H1–H3, M1–M6, L1–L9).
Written by the reviewing (Opus) session for an execution session. Every root cause below was
**verified on the live DB / code**. Do not re-investigate; implement. Line numbers are
approximate: re-anchor with the grep given.

## Ground rules (read once)

- Repo `CLAUDE.md` hard rules apply. Key ones here: no math in `web/`; never hand-edit
  `web/src/lib/api/`, so after any schema change run `npm run gen:api`. Never render 0 for
  missing data. **No league team/owner names or Sleeper usernames** in tracked files, tests or
  commits (public repo); use `team_id`. NFL player names are fine.
- Tests live in **`tests/`**, not `tests/dashboard/` (CLAUDE.md's command list is stale). Run one
  file while iterating: `uv run pytest tests/test_x.py -q`.
- The mixed-era fixture (`mixed_client` / `mixed_era_db_path` in `tests/conftest.py`, built by
  `tests/sleeper_fixture.py`) has a Sleeper season whose **pending week is 9**
  (`tests/test_d3_current_season.py` `PENDING_WEEK`, `SLEEPER_YEAR`). Use it for 2026-shaped tests.
- **Golden snapshots** (`tests/golden/fixture/*.json`, `tests/test_legacy_parity.py`) freeze legacy
  API output. If a fix intentionally changes legacy output (M2 changes flag copy), regenerate with
  `DZ_UPDATE_GOLDEN=1 uv run pytest tests/test_legacy_parity.py -q`, then check with
  `git diff --stat tests/golden` that **only** the intended strings changed. Say so in the commit.
- Playwright **visual baselines**: Home copy changes (M1/M6) will break the Home screenshot. Refresh
  only the affected baseline (`npx playwright test --update-snapshots <spec>`, using the pinned
  Playwright) in the final verify step, and confirm visually.
- The live BFF on :8800 / SPA on :5173 may be running, pointed at the **live DB** (read-only). Use
  them for the click-through; never write to the DB.
- Formatters: `uv run ruff format` on touched Python files; `npm run format` in `web/`.
- Commit trailers (this repo's format, **not** Co-Authored-By):
  ```
  AI-Model: claude-sonnet-5-5
  Prompted-By: ocmooch <https://github.com/ocmooch>
  Reviewed-By: ocmooch <https://github.com/ocmooch>
  ```
- Git: cut each branch from `dev`; commit on the branch. **Ask the user once before pushing or
  opening PRs** (PRs target `dev`). Never merge. Never commit to `dev`/`main`.

## Branches (in order)

| # | Branch | Items | Size |
|---|---|---|---|
| 1 | `feature/review-timeline-rule-diff` | H1 | S |
| 2 | `feature/review-player-pending-week` | H2 | S |
| 3 | `feature/review-matchups-default-week` | H3 (+L6) | S |
| 4 | `feature/review-copy-pass` | M1, M2, M4 (note), M5, M6, L1, L3, L5 | M |
| 5 | `feature/review-polish` (optional, if context allows) | L2, L4 | S |

Out of scope for this session: **M3** (playoff-race clinch/eliminate needs its own PLAN; flag it
to the user), **L7** (upstream `leagues` row; danger-zone), **L8** (performance), **L9** (user's
data decision).

---

## 1. H1: timeline scoring-rule diff (`src/ff_dashboard/analytics/league_history.py`)

Anchors: `grep -n "_rule_signature\|_scoring_rule_changes\|changes\[:8\]\|_fmt_rule_value" …`

Root cause: `_rule_signature` includes `raw_text`. 2026 Sleeper rules have
`raw_text = "sleeper:<key>"` while 2025 has prose ("Touchdowns: 6 points"). Identical values
therefore read as "changed", and `return changes[:8]` drops the rest. Live data: the 2025→2026
transition has **0 real value changes and 7 real additions**. These are `defense/blocked_kicks`,
`defense/defensive_2pt_returns`, `misc/fumble_return_tds`, plus the 40+ yd play bonuses and the ST
fumble-recovery rule. Confirm the exact keys with a DB query (rules for `season_id` 1 vs 17).

Fix:
1. `_rule_signature` → `(points_per_unit, unit_size, flat_points)` only. `_rule_key` already holds
   category/stat_key/thresholds. Do not compare `raw_text`.
2. Labels: one helper turns a rule into display text. Use `raw_text` only when it doesn't start
   with `"sleeper:"`, else build one from the values (reuse the `_fmt_rule_value` fallbacks).
   Name a rule from the prior season's prose when available, else humanize
   `category: stat_key` (`blocked_kicks` → "Blocked kicks"). Never show `sleeper:` keys.
3. Remove the `[:8]` truncation; return all changes. Read `LeagueHistoryPage.tsx` around the
   `scoring_rules` category to confirm the page already groups or collapses long lists. If it
   doesn't, add collapse in the SPA (presentation only) rather than truncating in the BFF.
4. Tests (`tests/test_league_history.py`): a pure unit test of `_scoring_rule_changes` with
   two in-memory rule sets. (a) Same values, different raw_text → **no** change. (b) A new key →
   one "added" change whose label has no `sleeper:`. (c) A changed value → one "changed". (d) More
   than 8 changes → all returned. Then an endpoint check on `mixed_client` that the Sleeper
   season's timeline entry has no `sleeper:` text.
5. Verify live: `curl -s localhost:8800/v1/league/timeline` shows only the additions for 2026
   (restart the BFF if it doesn't hot-reload).

## 2. H2: player page pending week (`src/ff_dashboard/analytics/players.py` `player_scoring`)

Anchor: `grep -n "def player_scoring\|roster_points_by_week\|classify_zero" …`

Root cause: roster rows for the pending week carry Sleeper's live `platform_points = 0`. The week
becomes `points 0.0, zero_reason did_not_play` (the live example is Jahmyr Gibbs, id 8933, wk 14).

Fix: resolve the season row for `season_year` and get
`pending = set(week_state(session, season_id)["pending_weeks"])` (from
`ff_dashboard.analytics.platform`, the helper `teams.py` uses at ~L179). Skip pending weeks in
both the scored and roster loops, so they're absent from `weeks` and from `total_points`. A legacy
season returns an empty `pending_weeks`, so legacy output is unchanged (goldens must not move).

Check the siblings in the same file the same way: `player_insights` (best week) and
`ownership_timeline`. Skip a pending week only where it would add a fake 0 or a fake result.
Ownership spans are rosters, which are real, so leave them.

Tests (new `tests/test_review_player_pending_week.py` or extend `test_d3_current_season.py`):
on the mixed fixture, find a player rostered in `PENDING_WEEK` (query the fixture DB). Assert
`/v1/players/{id}/scoring?season={SLEEPER_YEAR}` has no week `PENDING_WEEK` entry and that
`total_points` equals the sum of the returned weeks. Live check: player 8933 season 2026 has
weeks ≤ 13 only.

## 3. H3: Matchups default week (`web/src/features/matchups/MatchupsPage.tsx`)

Anchor: `grep -n 'params.get("week")' …` (~L127)

Fix: when `?week` is absent:
- For the in-progress season, use the current-season payload (`web/src/lib/currentSeason.ts`
  `fetchCurrentSeason` → `pending_week`, else `last_finalized_week`) if its `season_id` equals the
  selected season.
- Otherwise use the selected season's final week, `regular_season_weeks + playoff_weeks` from the
  season summary the page already fetches.
- Fall back to 1 while loading. Avoid a flash: don't render week 1 games, then jump; wait for the
  default or show the skeleton.
- Keep `?week=` authoritative. Picking a value from BFF fields is presentation, not metric math.
- **L6 (same branch):** for a selected week > `regular_season_weeks` with no games, the empty state
  should say the playoff pairings are on the Playoffs page and link `/playoffs`, instead of "No
  games this week".

Tests: extend `web/src/features/matchups/matchups.test.tsx`. Cover the in-progress default to the
pending week, the completed-season default to the last week, and `?week=` overriding both. Existing
tests use `/matchups?week=1` and `?week=9`; keep them passing.

## 4. Copy pass

- **M1** Home "Top scorers" card (`web/src/features/home/HomePage.tsx`; it uses
  `/v1/stats/top-scorers`, which returns best single player-weeks): retitle it "Best single
  weeks" and show "wk N" on each row (the field exists). Don't change the Stats tab semantics.
- **M2** `src/ff_dashboard/analytics/matchup_flags.py` ~L296–305: the `monster_team_weeks` entries
  are the top-N (3) starter weeks in rank order. Carry the rank (1-based, from
  `_top_starter_weeks` order) and write `"— top performance of the season"` for rank 1,
  `"— #2 starter week of the season"` / `"#3 …"` otherwise. Update `test_matchup_flags_unit.py`.
  Regenerate goldens and verify that only flag `detail` strings changed.
- **M4** `web/src/lib/platform.ts` ~L247: the note claims the figure "can run above" Sleeper's,
  but live it runs *below* for 6/12 teams. Make it direction-neutral: "…so it can differ
  slightly from Sleeper's figure." Do **not** swap in Sleeper's `ppts` (that's a product decision;
  list it under open questions in the PR).
- **M5** `web/src/features/draft/DraftPage.tsx` ~L207–211: drop the substring test. Hide the team
  name only when it equals the Sleeper fallback `` `${owner_name}'s Team` `` (case-insensitive).
  Add or adjust a unit test with an owner whose real team name contains the owner name.
- **M6** Home stale line "Playoff bracket structure is not inferred until the bracket endpoint is
  proven." (`HomePage.tsx`): remove it. About page (`web/src/features/about/AboutPage.tsx`, or BFF
  `/v1/meta/coverage` if the text is served from there; grep "reconstructed" / "NFL.com roster"):
  make the rows era-aware. NFL.com 2010–2025 is reconstructed or verified as today; Sleeper 2026+
  standings/lineups/matchups are official platform data.
- **L1** Integers rendered as decimals. Stories "LOSSES BY 5 OR FEWER 18.00" and "REPEATED NAMES
  4.00" (`web/src/features/stories/` or the Home story cards); owner story "9.00 actual vs 7.00
  expected" and "cost them 3.00 wins" (`/v1/owners/{id}/story` detail strings or the SPA
  formatter); standings luck "-0.00". Fix at the formatting point: whole-number counts → no
  decimals. Normalize the −0 → 0 sign in the shared formatter (`web/src/lib/format.ts`). If the
  string is built in the BFF, fix it there and add a unit assertion.
- **L3** In-progress season copy. The standings rank chart legend "gold = champion · red = Sacko"
  should drop that clause when the season isn't completed. The Playoffs "Power at playoff entry /
  who entered the bracket strongest" card should hide until the regular season is final, or say
  "so far". Key both on the season `status` / week-state fields, not dates.
- **L5** Team page Lost bids: when the winning team equals this team, render "superseded by your
  $N bid". Map Sleeper's "Unfortunately, your roster will have too many players after this
  transaction." to "Not processed: roster full". Do the mapping in the BFF
  (`analytics/faab_market.py` / team transactions) so the SPA stays logic-free.

## 5. Optional polish

- **L2** Rivalries "Currently riding" (`/v1/rivalries/insights`): only list streaks where both
  managers are active.
- **L4** Box score: no projection "value" for RES/IR slot rows; don't show an injury badge on a
  BYE row; DST short labels should use the team nickname ("Broncos") rather than "D. Broncos". The
  draft-impact chart label for suffixed names should not collapse to "Jr.".

## Verify (once, at the end of each branch, or once for the batch)

Use the `green-gate` skill (quiet, failures only). Then click through on :5173 for each touched
view: Timeline 2026, Player 8933, Matchups (no `?week`), Home, Draft 2026, Standings, Team 202.
Update `PROGRESS.md` (one short entry) and `CHANGELOG.md` per repo convention. When all
are done, tell the user the review doc's items that remain (M3, L7–L9) and that this plan can be
archived.
