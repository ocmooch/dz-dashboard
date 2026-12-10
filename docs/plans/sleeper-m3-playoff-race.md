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

### 0.1 Sleeper's own "Playoff Scenarios" view (user, 2026-12-10)

The Sleeper app has a "Playoff Scenarios" link at the top of its Standings section. It breaks down
berth and bye clinching scenarios, including what has to break each team's way. Its standings also
flag teams that have clinched or been eliminated. The user's direction:

- **Treat it as the source of truth** for the dashboard's own analysis (accuracy check), and as
  **presentation guidance** (what to say, and when).
- **It appeared only this week** (week 14). So: tell users the race view will arrive as the
  playoffs approach, but don't show noisy scenario analysis before the picture has real clarity.
  Some members will still be curious about seeds, berths and byes in weeks 13–14, so an earlier,
  quieter view has value.

**It isn't in any API we can use.** The public API (docs.sleeper.com) has only
`winners_bracket` / `losers_bracket` for playoffs. A grep of every captured Sleeper payload through
2026-12-09 (rosters, league, brackets, transactions) finds no clinch, scenario or odds field. The app's
view runs on Sleeper's private internal API. We don't scrape it: it's undocumented, and it would need a
time-critical job (against the retroactive-capture preference). So the comparison is **manual**: a
transcript of the Sleeper page, recorded with `team_id`s only (no names, public repo), becomes the
known-answer fixture in §6.

The user saved the week-14 page as **mobile screenshots** (2026-12-10). The view exists only in the
mobile app, not on the desktop site. Expect it to be transient: it may be redesigned, moved or
dropped in a later season. So nothing in the dashboard depends on it. It is a reference only, and its
absence renders nothing.

### 0.2 Sleeper's seeding is already captured (bracket = standings-as-bracket)

The app also shows standings as a bracket with the current seeds. That is the public
`winners_bracket` / `losers_bracket` payload, which the Wednesday capture already stores (Sleeper
regenerates it with the current seeds until week 15). Checked on the 2026-12-09 capture: the
positions match our wins-then-PF order exactly.

- Winners: round-2 `t1` of match 3 = seed 1, match 4 = seed 2 (the byes). Round 1 = 4 v 5 and 6 v 3.
- Losers: the same template for 7th–12th.

Use: a **seed cross-check that runs itself.** Each captured pre-playoff bracket must agree with our
`seed`s. Test it on the fixture, plus a live check in VERIFY. Read the positions from
`playoff_brackets` (`team1_from` / `team2_from` say which slot is a bye). Don't hardcode one
template: derive the seed of a bye slot and a round-1 slot from the bracket structure, so 4-, 6- and
8-team fields all work.

Gap: `playoff_brackets` holds only the latest bracket (unique per match). The raw store is
content-addressed, so each changed weekly bracket survives there. A per-capture **seeding history**
(seeds as of each week, straight from Sleeper) would be an upstream additive read. Log it in
`ACTIVE_WORK.md` as a danger-zone ask; M3 doesn't need it.

### 0.3 Automating the Scenarios reference (separate upstream spike, not part of M3)

The goal is to pull the mobile view without relying on someone remembering screenshots. Options,
best first:

1. **Find the app's endpoint once.** Proxy the phone through `mitmproxy` on the LAN for one session
   of opening Playoff Scenarios (the user's phone, so the user's hands), and record the request. If
   it is a plain HTTPS/GraphQL call, the **existing Wednesday capture** fetches it best-effort for
   active seasons: raw stored, never blocking, absent means "not captured". That adds no
   time-critical job, because the Wednesday after week N−1 finalizes is exactly when the view exists.
   - **Risks:** the app may pin certificates (then discovery fails, and we stop there). It probably
     needs the user's session token (a secret to store, and it expires). The schema can change
     without notice. Using a private API may be against Sleeper's terms, so the user should check
     them before step 1. It is their own league's data, read-only, once a week.
2. Android emulator + the app + UI-text dump (uiautomator/Appium) on a schedule. It works around
   certificate pinning, but it is heavy and breaks on every redesign. Not recommended.
3. Fallback, always available: screenshots, transcribed with ids only.

Recommendation: our engine is the product, and it is fully automated from public data. The bracket
(§0.2) automates the seed check. Option 1 is worth one time-boxed spike, after the user checks the
terms. Without it, one transcription per season (week N−1) stays the scenarios oracle.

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

### 2.1 Scenarios: "what needs to break your way" (`playoff_scenarios`, same module)

```python
def playoff_scenarios(
    teams: list[RaceTeam], remaining: list[tuple[int, int]], field_size: int,
) -> dict[int, list[dict[str, Any]]] | None:
    """team_id -> one entry per goal still undecided ("bye", "berth", or "seed:<n>"):
    {goal, conditions: [[cond, ...], ...]}. The outer list is OR, the inner list is AND.
    None unless the exact method applies."""
```

- Conditions are game results (`{"kind":"result","team_id":X,"result":"win"|"loss"|"tie"}`) and
  points-for comparisons. A PF comparison reads "X outscores Y by more than the PF gap this week":
  `{"kind":"outscore","team_id":X,"other_id":Y,"margin":gap}`. This is the only way a tie on win
  pct is decided, so it is exact, not a guess.
- From the enumerated outcomes, reduce each goal's winning outcome set to its **minimal sufficient
  condition sets** (prime implicants over ≤ 6–10 game variables; small). Order them by fewest
  conditions, as Sleeper does ("clinches with a win, OR a loss plus a 194 loss").
- Goals already decided produce no entry: a clinched or eliminated team just gets its badge.
- Prose is not built here: the BFF returns structure, and the SPA renders it from a fixed template
  in `lib/platform.ts` (render-only; the trust model "the analytics compute, the narration only
  narrates").

**Plausibility (user, 2026-12-10).** Decimal scoring makes game ties practically impossible, and
margins far outside a normal week are long shots. So:
- **Badges** stay strictly sound: a status shows only if it holds in every outcome, ties and extreme
  margins included. A "clinched" that is only 99.9% safe is not clinched.
- **Scenarios** leave out tie outcomes (as Sleeper does). Each path carries a plausibility from the
  season's weekly score distribution (mean/SD of counted weeks, a BFF helper, computed and not
  hardcoded). Paths below a threshold (default 0.1%, a named constant) are grouped as "N long-shot
  paths", collapsed, never deleted. An "outscore by N+" condition is shown with its margin, so readers
  can judge it.

Tests: the Sleeper transcript (§6), plus synthetic cases: one condition; an OR of two; a PF
`outscore` condition with the right margin; and no entry for a decided goal.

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
  `playoff_race_provisional: bool = False`,
  `playoff_race_phase: Literal["early","open","final"] | None` (§4.1),
  `playoff_scenarios: list[PlayoffScenario] | None` (a new schema: `team_id`, `goal`,
  `conditions: list[list[ScenarioCondition]]`; `null` outside `open`/`exact`).
- `BracketTeam` and `ByeTeam`: `seed: int | None = None`.
- Update `docs/05_API_CONTRACT.md` "Seasons & standings" + the bracket shape (fields only).
- Regenerate the client offline (`create_app().openapi()` + pinned `openapi-typescript`, see the
  handoff), never by hand.
- Legacy parity: new keys are `null` on legacy, so the live golden check needs no regeneration,
  except for routes whose payload hashes include null keys. If any hash moves, accept it with
  `scripts/snapshot_legacy_payloads.py --accept URL`, one URL at a time, after diffing. Never
  `DZ_UPDATE_GOLDEN=1`.

## 4.1 When to show what (the clarity gate; computed in the BFF)

Sleeper's timing is the guide. Certainty-backed facts can show any time, because they are never
noise. Speculation waits. The BFF emits `playoff_race_phase: "early" | "open" | "final" | null`:

| Phase | Rule (data-driven, no hardcoded week) | Standings shows |
|---|---|---|
| `early` | active season, gate not met | playoff line, current seed, the badges that are certain (rare this early). A one-line note: "Playoff scenarios open as the race takes shape." An opt-in, collapsed **"Early look"**: seed ranges from the `bounds` method, labelled as wide. |
| `open` | gate met: any team clinched or eliminated, **or** ≤ 2 regular-season weeks remain (pending week included) | everything in `early`, plus a **Playoff Scenarios** panel (§2.1) when the method is `exact`. Otherwise seed ranges only. |
| `final` | regular season final | line, final seeds, the badges (all decided). No scenarios panel. |

- The badge rule is unchanged: a status shows only when it is proven, in every phase.
- "≤ 2 weeks", or the first clinch or elimination: **confirmed by the user (2026-12-10).** Sleeper
  showed its view at 1 week left; the user expects curiosity around weeks 13–14.
- Exact scenarios with 2 weeks left need week 15's pairings too. Our capture stores only weeks up to
  the current one. If Sleeper's matchups endpoint returns future pairings, upstream could store
  them; that is a danger-zone ask, so log it in `ACTIVE_WORK.md` and don't block on it. Until then, a
  2-weeks-left `open` phase shows seed ranges (bounds), and scenarios appear with 1 week left.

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
- **Sleeper cross-check (the accuracy oracle):** the user's transcript of Sleeper's Playoff
  Scenarios page for 2026 week 14 is **transcribed (2026-12-10)** in
  `tests/dashboard/fixtures/sleeper_scenarios_2026w14.json`: standings, pairings, visible badges,
  every scenario, and presentation notes, with `team_id`s only. Teams were matched to ids by the
  PF figures Sleeper prints (every "lead" equals our PF gap to the cent).
  **Verified in the PLAN session** with a 400k-sample simulation of week-14 scores:
  - **Every Sleeper path is sufficient** under our model (wins, then season PF; top 2 = byes):
    0 counterexamples. This confirms the tiebreak and the bye count.
  - **Sleeper's list is not exhaustive.** Our model finds byes in cases no listed path covers.
    For example, 195's only card requires staying ahead of 200 in PF even when 200 loses (and so
    can't tie). Sleeper shows a short, curated set of sufficient paths, ignores game ties, and
    resolves PF ties at 0.01 ("by 81.53+" against a lead of 81.52).
  - So the oracle test asserts: (a) every Sleeper path implies the goal in our engine; (b) the badges
    match (202 top seed; 194/195/197 clinched; the 5 teams that can clinch a bye = our undecided
    bye goals); (c) each of our condition sets is minimal. It does **not** assert equality with
    Sleeper's list: our engine is allowed to be more complete. Port the simulation as a property test
    (seeded, ~20k samples, so it runs quickly).
  - **Re-run with realistic scores** (normal, the 2026 weeks 1–13 mean 122.75 / SD 29.63; user's point:
    huge margins and ties are near-impossible with decimal scoring). The uncovered byes for 195/199/200
    fall to ≤ 0.08%, which are long shots. **One realistic case remains:** 197 wins, 199 and 200 win,
    195 loses, and 197 stays ahead of 199 (3.26) and 200 (14.46) in PF. Probability ≈ 2.7%, which is
    17% of 197's byes. Plain wins→PF gives 197 the bye there, but Sleeper lists no path. Either Sleeper
    curates its list, or it resolves 3+-team record ties differently from a plain PF sort. **Open
    (M3-Q1):** settle it with the next 3+-way record tie in Sleeper's captured bracket seeding (§0.2).
    That is an automatic check after every capture. Until then, the engine stays wins→PF, which is the
    rule every listed Sleeper path agrees with.
  - Property test: sample from the season's own score distribution (seeded), not uniform, so the
    check weights realistic outcomes.
  - Presentation takeaway: show Sleeper-like short paths first (fewest conditions), and the full list
    behind "All paths".
- Bracket seed cross-check (§0.2): seeds from `playoff_brackets` slot structure == our `seed`s on the
  fixture; a 4- and 8-team synthetic bracket derive correctly.
- Phase gate: `early` / `open` / `final` transitions (a lopsided race opens early; a close race opens
  at ≤ 2 weeks; a final season is `final`; legacy is `null`).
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
- The badges and scenarios match the Sleeper Playoff Scenarios transcript (§6), with every
  difference explained. The phase gate shows the scenarios panel only in `open`.
- The Playoffs bracket shows seed numbers on Sleeper seasons, matching the standings seeds.
- Legacy seasons render unchanged (null fields, no line, no seeds); live golden 0 failing.
- Full gate green (pytest, ruff, mypy, gen:api drift, format:check, typecheck, vitest, e2e);
  click-through of 2026 Standings + Playoffs on the live DB; `PROGRESS.md` updated.

## 8. As built (2026-12-10)

Deviations from §1–§6, all small:
- **Bounds emits `seed_range`** (sound, wide) instead of `null`: §4.1's Early look needs it.
- **Scenario goals are `bye` and `berth` only**, with no `seed:<n>` (Sleeper shows only these two).
  Conditions are Sleeper's two PF phrasings, `stay_ahead` (`lead`) and `outscore` (`by` = gap +
  0.01), not one `outscore` with a signed margin. Each entry carries `shared` (conditions common
  to every path), like Sleeper's "with … plus any one of these".
- **Implied conditions are dropped.** One example: "stay ahead of 194" when 197 beats 194 and the
  path already needs to stay ahead of 197. Sleeper lists such redundant conditions; ours are
  minimal (tested by sampling).
- **Bracket seeds show only when the standings seeds fit the bracket's structure** (byes = top
  seeds; each round-1 pair sums to byes+field+1), so a bracket seeded another way shows none, never
  wrong ones. The decided test fixture is seeded by points and shows none. The mixed fixture and
  live 2026 fit (4v5, 6v3, byes 1/2).
- The race is opt-in on `compute_standings` (`race=`, `scenarios=`), so other callers don't pay for it.

Oracle result: every Sleeper path is sufficient in our engine. Our path set is exactly the goal
(sound and complete, no tied games; property test on normal and uniform scores). The badges match,
and the 5 card teams match ("5 teams can clinch this week"). Live 2026 through week 13: exact
method, open phase, the same 6/6 split, 202 has the bye.

