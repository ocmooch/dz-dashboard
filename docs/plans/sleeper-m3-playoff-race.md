# M3 — Playoff race on Standings + seeds on the bracket (PLAN)

Source: review item M3, `docs/reviews/2026-12-sleeper-era-review.md`. Branch for BUILD:
`feature/sleeper-m3-playoff-race` → PR to `dev`. Written 2026-12-10, with 2026 week 14 (the last
regular-season week) pending.

## 0. Timing and the live picture (read first)

The live state was computed read-only on 2026-12-10, through week 13. Week 14 has 12 unfinalized
rows (6 games).

- **The field is already decided.** 6 teams have clinched and 6 are eliminated, on wins alone.
  The 7th-place team is 6-7, and six teams already have 8 or more wins.
- **What is still open is seeding and byes.** `team_id` 202 (11-2) has clinched seed 1 and a bye.
  The second bye is between 194 (9-4) and four 8-5 teams (195, 197, 199, 200), and points-for
  decides a tie.
- Once week 14 finalizes (the Wednesday 2026-12-16 capture), the race has nothing left to show
  until 2027's late season. After that, the bracket seeds and the final playoff line still matter.

So BUILD should land before 2026-12-16 if the race is to be seen live. Otherwise it ships as the
final-state view (line + seeds) plus next season's race. Tell the user this.

## 1. Scope

Hard requirements (from the review):
- Standings gets BFF-computed **seed** and clinched / eliminated status, plus a **playoff line**.
- The Playoffs bracket shows **seed numbers**.
- All the math is in `analytics/`. The SPA only renders. The pending week counts as remaining
  games, never as a result (`00` §3).

Defaults (my choices, change them in review if wanted):
- One enum `playoff_status` instead of two booleans: `clinched_bye | clinched | alive |
  eliminated`, or `null`. One field can't contradict itself, and the SPA maps it to one badge.
- `seed_range` (best and worst possible seed). Added because the seed race is what's live this
  week (§0).
- **Byes:** `bye_count = 2^ceil(log2(field)) − field` (6 → 2). Checked against the official
  bracket: round 1 has `field − bye_count` teams.
- **Field size** comes from the stored Sleeper settings (`settings_snapshot.settings.playoff_teams`).
  Legacy seasons have no stored field size (`league_changes.py`: "field size not derivable"), so they
  get `playoff_field_size = null`: no line, no status, no seeds. That is a gap, never a guess.
- **Tiebreak:** wins (ties count half) first, then points for. `playoff_seed_type = 0` is Sleeper's
  default. `compute_standings` already sorts this way, and the review verified that the bracket
  seeds match standings order. No need to ask the user. Pre-2019 NFL.com rules are not reused.
- The race is computed only for the **current view**: `through_week` absent, or at least the last
  finalized week. An earlier as-of-week view returns `null` race fields, with no back-projected race.

Out of scope: seeds on legacy brackets (needs a decision on field size per season; note it in
`ACTIVE_WORK.md`), magic numbers, and win-probability odds.

## 2. Metric: `analytics/playoff_race.py` (new, pure — no Session)

```python
Outcome = Literal["a", "b", "tie"]

@dataclass(frozen=True)
class RaceTeam:
    team_id: int
    wins: int; losses: int; ties: int
    points_for: float
    games_left: int          # remaining regular-season games, the pending week included

def playoff_race(
    teams: list[RaceTeam],
    remaining: list[tuple[int, int]] | None,   # known remaining pairings; None = not all known
    field_size: int,
    *,
    exact_limit: int = 10,                     # enumerate 3**n outcomes only when n <= this
) -> dict[int, dict[str, Any]] | None:
    """team_id -> {seed, seed_range, playoff_status}, plus a top-level "method".
    None when field_size is falsy or >= len(teams)."""
```

Rules (each a test):
- **Regular season final** (no games left): `seed` = rank if within the field, else `null`.
  Status is `clinched_bye`, `clinched` or `eliminated` from the final rank. `method = "final"`.
  If Sleeper's `teams.made_playoffs` is set and disagrees, that is a test failure, not a silent
  override.
- **Exact** (all remaining pairings known, `len(remaining) <= exact_limit`): enumerate W/L/T for
  each game. For team X in each outcome, *ahead* = teams with a better win pct, *tied* = teams with
  the same win pct.
  - A tie on win pct goes to points for, which can't be known while either team has a game left.
    So a tied team counts against X (pessimistic) when we test a clinch, and for X (optimistic)
    when we test elimination.
  - Exception: when **both** teams have `games_left == 0`, their PF is fixed, so compare it.
  - `clinched` ⇔ in every outcome, `ahead + tied_against < field`. `clinched_bye` is the same test
    with `bye_count`. `eliminated` ⇔ in every outcome, `ahead + tied_lost >= field`.
  - `seed_range` = (min over outcomes of best seed, max of worst seed), capped at `field + 1`,
    which means "out".
  - `method = "exact"`.
- **Bounds** (some pairings unknown, or too many games): each team independently gets
  `[wins, wins + games_left]`. Clinched/eliminated use the same pessimistic/optimistic tests on
  these bounds. That is sound but may say `alive` more often than exact. `seed_range = null`,
  `method = "bounds"`.
- `seed` (current) = rank by wins then PF, if within the field, else `null`. While active it is
  provisional, and the payload says so.

Known-answer tests, `tests/dashboard/test_playoff_race.py` (synthetic, no DB):
1. The live 2026 shape (§0, anonymized ids 1–12): 6 clinched, 6 eliminated. Team 1 is
   `clinched_bye` with `seed_range (1,1)`. The 9-4 team is `clinched` with range (2,6). The 8-5
   teams have range (2,6). The 6-7 team is `eliminated`. Check the exact values in BUILD by hand.
2. Head-to-head coupling: 4 teams, field 2, the two chasers play each other. Exact clinches the
   leader, and bounds leaves it `alive`. Bounds must never claim a status that exact contradicts.
3. A win-pct tie where both teams have no games left: PF decides (clinched, not alive).
4. A win-pct tie with a game left: alive, never clinched on PF.
5. A tie outcome (`"tie"`) changes the status. Without T in the enumeration, a clinch would be
   claimed wrongly.
6. `remaining=None` → bounds, `seed_range` null.
7. More games than `exact_limit` → bounds.
8. Final season → the `final` method. `made_playoffs` agreement is checked in the route test.
9. Gap: `field_size=None` or `field_size >= len(teams)` → `None` (the route emits nulls, never 0
   or `alive`).
10. `bye_count(6) == 2`, `bye_count(4) == 0`, `bye_count(5) == 3`.

## 3. Wiring

- `analytics/standings.py::compute_standings`: when it is the current view, build `RaceTeam`s from
  the rows. `games_left = reg_weeks − games counted`, with the pending week counted as left. Pending
  week pairings come from `game_state.is_pending` matchup rows, deduplicated as `team_id <
  opponent`. Later unplayed weeks have no rows, so `remaining = None` → bounds.
- Field size: a new helper `analytics/platform.py::playoff_field_size(season) -> int | None`. It
  reads `settings_snapshot["settings"]["playoff_teams"]` for Sleeper and returns `None` otherwise.
- `analytics/brackets.py::official_bracket`: add `seed` to each team and bye team, from the same
  standings seeding (`compute_standings(...)["rows"]`, `seed`). For the pre-generated bracket while
  the regular season is active, the seeds are provisional (the bracket's `is_provisional` covers it).
  Test: round-1 pairings are seeds 3v6 and 4v5, and the byes are 1 and 2.

## 4. API (`api/schemas.py`; no new route)

- `StandingRow`: `seed: int | None`, `seed_range: list[int] | None` (two items),
  `playoff_status: Literal["clinched_bye","clinched","alive","eliminated"] | None`.
- `Standings`: `playoff_field_size: int | None`, `playoff_bye_count: int | None`,
  `playoff_race_method: Literal["final","exact","bounds"] | None`,
  `playoff_race_provisional: bool = False`.
- `BracketTeam` and `ByeTeam`: `seed: int | None = None`.
- Update `docs/05_API_CONTRACT.md` "Seasons & standings" + the bracket shape (fields only).
- Regenerate the client offline (`create_app().openapi()` + pinned `openapi-typescript`, see the
  handoff), never by hand.
- Legacy parity: new keys are `null` on legacy, so the live golden check needs no regeneration,
  except for routes whose payload hashes include null keys. If any hash moves, accept it with
  `scripts/snapshot_legacy_payloads.py --accept URL`, one URL at a time, after diffing. Never
  `DZ_UPDATE_GOLDEN=1`.

## 5. SPA (render only)

- `web/src/features/standings/StandingsPage.tsx` (Record lens, the single overall table for 2020+):
  - a **Seed** column (`—` when null; the column is hidden when `playoff_field_size` is null);
  - a status `Badge` per row ("Bye clinched", "Clinched", "Eliminated"; nothing for `alive`). The
    title tooltip shows `seed_range` ("Seed 2–6 possible");
  - a **playoff line**: a ruled divider after row `playoff_field_size`, labelled "Playoff line";
  - a footnote while `playoff_race_provisional`: "Week N is awaiting final; the race counts it as
    still to play." Under `bounds`, add "Clinched/eliminated are shown only when certain."
  - Copy goes in `web/src/lib/platform.ts`, beside the existing pending copy.
- `web/src/features/playoffs/PlayoffsPage.tsx`: seed number before the team name in bracket cards
  and bye lists (`(3) Team`), only when `seed` is non-null.
- Primitives: the existing `Table`, `Badge`, footnote style. No new primitive.

## 6. Tests (per `08`)

- Unit: `tests/dashboard/test_playoff_race.py` (§2, 1–10), plus a `playoff_field_size` /
  `bye_count` test.
- Route/contract: extend `tests/test_d5_brackets.py` (decided fixture: final seeds, round-1
  pairings 3v6/4v5, `made_playoffs` agreement), and add a standings test on the mixed-era fixture
  (in progress, pending week → `exact` or `bounds`, `playoff_race_provisional` true). Legacy season →
  all new fields null.
- Golden: the fixture goldens for standings/bracket will change (new keys). Regenerate only those,
  and diff before accepting.
- Component (vitest): `StandingsPage.test.tsx` (line position, badges, hidden column on null field
  size), `PlayoffsPage.test.tsx` (seed prefix shown/hidden).
- e2e: extend `e2e/sleeper.spec.ts` standings step (line + a badge visible). Run e2e on the
  combined state before merging (handoff lesson).

## 7. Done when

- Standings for an in-progress Sleeper season shows seeds, a playoff line and clinched/eliminated
  badges that match a hand check of the live DB (§0) — the BFF computes them, and the SPA does no
  math.
- The Playoffs bracket shows seed numbers on Sleeper seasons, matching the standings seeds.
- Legacy seasons render unchanged (null fields, no line, no seeds); live golden 0 failing.
- Full gate green (pytest, ruff, mypy, gen:api drift, format:check, typecheck, vitest, e2e);
  click-through of 2026 Standings + Playoffs on the live DB; `PROGRESS.md` updated.
