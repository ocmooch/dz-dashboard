# ACTIVE_WORK.md — dz-dashboard (the single forward-work doc)

The consolidated, **non-archived** record of everything not yet done: remaining tasks, blockers,
open decisions, the upstream program, and deferred enhancements. This is the **forward-looking**
companion to `docs/archive/COMPLETED_WORK.md` (finished work).

Read order at session start: `PROGRESS.md` → the relevant `docs/09_ROADMAP.md` row → this file for
the open scope → the cited finding in `docs/reviews/2026-06-in-browser-review.md` if it has an
F-number.

**No milestone is in flight (2026-12-10).** The Sleeper era (D0–D8), the 2026 go-live, M3 and the
review polish are all merged. §0 is the reconciled list of what is still open.

Status key: ☐ todo · ◐ in progress · ⊘ blocked (needs an input/decision) · ⤴ upstream (out of this
repo, in `../danger-zone` / ff-pipeline) · ☑ done.

---

## 0. At-a-glance — what is actually open

**Last reconciled 2026-12-10** against `dev` (after PR #167) and the live DB (read-only queries).
The dashboard is **functionally complete and fully merged**: P0–P12, every review fix-pass, the
Sleeper era D0–D8 (v0.5.0) and the 2026 go-live (2026-11-10), the Sleeper-era review fixes, M3 playoff
race (v0.7.0) and the review polish (#167). There are **no open feature branches.** What remains:

**Dashboard (small, none blocking)** — detail in §5:
- ◐ Track 1 of `docs/plans/followups-2026-12.md` built on `feature/followups-2026-12` (2026-12-10):
  FAAB % of budget per team (A5), `is_move` deleted (A6), legacy seeds read from the bracket (A2),
  byes by seed (A3), the `*` hint names snapshot-IR players (A7), division Potential column (A8).
- ☐ M3-Q1 stays open: the 2026 4-way 8–5 tie is consistent with plain PF, but week 14 is pending (§5).

**Upstream (`../danger-zone`)** — detail in §2:
- ◐ F-25 player-metadata residuals (`last_season` / `rookie_year` nulls, ghost-player policy).
- ☐ M3 asks: per-capture seeding history; future-week pairings.
- ☐ FFC 2025 ADP — absent at the source; nothing to do until FFC republishes.

**Decisions (2026-12-10, agent, delegated by the user):** M4 closed (no swap), and the field size, F-25
policy and deferrals are decided in `docs/plans/followups-2026-12.md`, which is the build plan for
everything above.

**Later**
- ☐ League-history expansion (§3) — needs the per-season config ledger.
- Phase 3 (exploratory) — NL "league historian" brainstorm; a local note, not a milestone.

**Live 2026 re-walk** ☑ (2026-11-10). One bug fixed then (Home's last-season champion card). Player
Status fills in week by week from the 2026-11-09 capture start; 2026 projections were backfilled
upstream (danger-zone v2.0.3).

**Closed since the last revision of this doc (verified 2026-12-10):** Home champion-card stale bracket
copy (c91c1cf); Playoffs "Power at playoff entry" now reads "Power so far" in an in-progress season
(c91c1cf); F-06, F-27, F-37, F-49, the DST gap, phantom week-1 teams and 2010 `effective_week` (§2, §5).
The conferences repair (#82) is recorded in §1 / §6.1; the Data Integrity program below.

**Record — Data Integrity & Coverage program** ☑ **(complete, merged)** (dashboard PR #77; upstream
crosswalk landed on `../danger-zone`). The structural fix for the recurring "works here but not
there" / wrong-`player_id` reports. All five units shipped (table kept as a record); the
merge-sequencing step is closed — danger-zone `player_identity_cluster` and dz-dashboard #77 both
landed.

| Unit | Repo | What | State |
|------|------|------|-------|
| **A** | dz-dashboard | Coverage matrix slice: `/v1/meta/coverage`, self-explaining projection gaps, identity-split *detection* (Part B2). | ☑ merged (#77) |
| **B** | ../danger-zone | `player_identity_links` on the live DB; seed the 18-group triage set (Mike Williams `1032↔25239`) + read-only `player_identity_cluster()` helper. Re-verified: Mike Williams is the only stranded-split; the other 17 are correct `no_link` decisions. | ☑ merged |
| **C** | ../danger-zone | Identity-aware ingest: nflverse `gsis_id` + Sleeper projection maps resolve linked members to the canonical player before writing, so reruns attach data to `1032` instead of re-stranding. Idempotency guard `test_reingest_does_not_restrand_linked_member`. | ☑ merged |
| **D** | dz-dashboard | Consume canonical (Part B1): box-score, team-roster, player-scoring, player-insight stat reads route through the cluster helper. `/matchups/1823` Mike Williams renders on roster id `1032`. | ☑ merged (#77) |
| **E** | both | Sleeper returns *hollow* rows (all-zero, `projected_points=0`) for **2010–2017** — real coverage begins **2018**. Dashboard requires a *real* projection value (2017 → `projections_not_captured`, 2018+ → real); upstream `_upsert_projections` skips hollow rows + a prune deleted them (live DB 522,143 → 40,759). Box score shows one top-level note, not a per-player chip. **Pre-2018 projections do not exist at the source — unclosable, surfaced honestly.** | ☑ complete |

Reference framing: `docs/handoffs/00-data-integrity-program.md`.

---

## 1. Conferences feature repair (dashboard) ☑

> Done (PR #82). Root cause and history are in §6.1.

Superseded by `docs/archive/bff-weekly-division-standings.md`: the live Phase 1 schema does not
actually contain the presumed conference table/column. The dashboard now owns a reviewed
2010–2019 NFL.com artifact, exact weekly in-division records, final source ranks, and the complete
historical division-table UI. 2020+ remains explicitly ungrouped.

---

## 2. The UP program — upstream / danger-zone (Phase-1 data & research) ⤴

These are **not dashboard PRs.** They live in `../danger-zone` (ff-pipeline). Each, when it lands,
retires one or more dashboard findings without a dashboard code change (read-only boundary), except
where a small additive consume-step is noted. Full finding text:
`docs/reviews/2026-06-in-browser-review.md`. Status re-verified 2026-12-10 against the live DB
(read-only) and danger-zone history. **Still open here:** F-25 residuals, the M3 asks, FFC 2025 ADP.
Everything else in this section is ☑ and kept as a record.

### M3 playoff-race asks ☐ ⤴ (additive)
- A per-capture **seeding history**: seeds as of each week, from the content-addressed raw brackets
  (`playoff_brackets` keeps only the latest).
- **Future-week pairings**, if Sleeper's matchups endpoint returns them.
Together these let a race with 2 weeks left run exactly, with scenarios.

### Inputs only you can supply (unblock these up front)

| Input | Needed by | Status |
|-------|-----------|--------|
| Season-length switch year(s): regular 1–13 → 1–14; playoff week shift | F-32 (shipped, config-driven) | ☑ dashboard derives from DB columns; exact switch year still unconfirmed |
| Waiver standard-order → **FAAB** switch point | F-37 | ✅ switch = 2021; bids landed upstream (2021–2025); team transactions log shows the bid; **weekly remaining-budget built** (`/v1/teams/{id}/faab-budget` + `FaabBudgetCard`) — see `docs/handoffs/faab-bid-capture.md` |
| Ownership-succession ledger (which owner held which team, which seasons) | F-06 | ☑ not needed: the upstream regen fixed owner/team attribution at the source (2026-06-10) |
| Pre-2016 scoring reconstruction trust check | F-27 | ☑ data landed (2010–2025) and validated against `nfl_com_points` (2026-06-23/24) |

### F-06 — Ownership-succession history ☑ (resolved upstream 2026-06-10)
**Resolved.** The danger-zone regen fixed owner/team attribution at the source: every played season has
12 ranked teams (2010–2026 verified 2026-12-10), the 192 owner-season invariant holds, the DJ/Cheese
split is correct, and mike's back-projected 2010–2015 slot/name was repaired (danger-zone `cc1c366`).
The dashboard override module was deleted and reads the raw `Owner`/`Team` columns. A durable
*human* override ledger is only wanted later, for §3. Original framing kept below.

A human/source ledger of which owner held which team across which seasons. There are 12 persistent
teams but >12 owners over time; owner ≠ team and tenures vary. **Blocked on a source/table.** Should
precede any schema or manager-record reinterpretation. The commissioner-history slice is the
template to mirror (migration + seed YAML + loader + `queries.*` helper) — see
`docs/archive/commissioner-history.md`. (See memory `owner-vs-team-identity`.)

### F-25 — Residual player-identity cleanup ◐ ⤴ (improved, not closed)
Rerun the player-audit queries in `docs/handoffs/players-audit-danger-zone.md` (use the
status-update counts), then fix or document the residuals upstream. Real-DB residual re-counted
2026-12-10 (5014 players now, incl. Sleeper-era rows):
- D1 `last_season IS NULL` = 276 (was 277 in June); still open.
- D2 league-rostered `rookie_year IS NULL` = 38; unchanged, open.
- D4 never-rostered / never-scored "ghost" players = 400; scope-policy decision still open.
- D5 duplicate same-player/season/week roster rows = **0** → resolved.
- D3 `is_active` semantics + stale `nfl_team` — needs a documented, stable definition.
- Cross-source `player_id` splits: ☑ closed by the Data Integrity program (#77 + danger-zone
  crosswalk and identity-aware ingest, see §0 record).
- NFL.com source-ID ownership leakage is now closed: an authenticated 2010–2025 draft/transaction
  sweep found and repaired 34 misassignments, the strict upstream audit reports zero, and the
  dashboard coverage matrix exposes any recurrence. Remaining F-25 work is metadata/scope cleanup,
  not roster/transaction identity ownership.
- Coordinated dashboard add: expose `last_season` on `PlayerOut` once D1 is fully populated
  (additive; run `gen:api` drift check in the same cycle).
(See memory `player-stub-duplicates`.)

### F-27 — Trust check on reconstructed pre-2016 scoring ☑ (validated 2026-06-23/24)
The data half is ☑ (F-51: `player_stats_scored` spans 2010–2025). The validation ran as the
bonus-scoring fidelity work: the reconstruction was diffed row by row against the scraped
`nfl_com_points`, the missing long-TD bonus and fumbles-lost keys were backfilled upstream, and the
BFF coalesces over `nfl_com_points` (`analytics/scoring.py`). Diverging rostered rows went
2635 → 574 → 368 → 127; the 127 left are all DST and documented below (DST gap). Canary: Vick 2010
wk10 reads 63.32. See `docs/archive/bonus-scoring-fidelity.md`.

### F-37 — Exact transactions & FAAB ☑
Upstream has dated, typed transaction rows, and the dashboard now reads them directly: the team
transactions log carries `transaction_type` + `executed_at` per acquisition and groups trades by
`executed_at` (`analytics/teams.py`), and the Sleeper-era D6 transaction market reads typed rows
including failed claims and pick/FAAB legs. The derived roster-diff (`analytics/transactions.py`) is
only the fallback. The one open FAAB item (market "% of budget" ignores credits) is in §5.

**FAAB capture landed upstream + surfaced on the dashboard — MERGED (PRs #90–#93, 2026-06-21).**
Danger-zone writes `extra_data.faab_bid` on `waiver_add` legs for 2021–2025 (214/241/214/205/182
rows; pre-2021 null). Dashboard: `_faab_bid()` reads a **$0 bid as a real free claim** (394/1056 bids
are `$0`; the old `or`-chain wrongly collapsed `0`→`None`), the winning bid is an accent `"$X FAAB"`
pill in the team transactions log, and **weekly remaining-budget** shipped (`team_faab_budget()`,
`GET /v1/teams/{id}/faab-budget`, `FaabBudgetCard`): $100 base (holds exactly for 2021/2023/2024/2025)
+ mid-season per-team **credits** parsed from the budget `setting_change` events (`team_id=NULL`,
matched by name), modeled as timestamped credits so the 2022 Team 083 +$37 refund reproduces.


### F-49 — Playoff / consolation metadata ☑
**Resolved on both sides.** The dashboard derives the tiers itself: `bracket.postseason_classification`
splits every postseason game into championship / playoff / consolation (+ the Sacko), and
`owners._playoff_participation` derives `made_playoffs` from it (2026-06-24). Sleeper seasons use the
official brackets (D5). Upstream now also populates `is_consolation`: 14 rows a season 2011–2025
(2010 had no consolation games). `made_playoffs = None` remains only where a bracket can't be split,
which is honest. Small cleanup: the `owners.py` docstring still calls `is_consolation` "unpopulated".
Original framing:

`Matchup.is_consolation` is `0` for all playoff rows and `is_playoff` is set on every post-season
game, so all 12 teams look like they advanced each season. The dashboard returns
`made_playoffs = None` unless a season's bracket is a proper subset of the league, and the bracket
view stays caveated where it can't prove advancement. **Fix source-derived `is_consolation` /
playoff-team metadata in ff-pipeline** (prefer fixing source flags over dashboard inference);
`made_playoffs` then resolves with no contract change.

### DST team-defense yards/sacks read low ☑ (fixed upstream; documented residual)
**Fixed 2026-06-23/24.** The `sack_yards_lost` sign bug, the relocated-franchise join (SD/OAK/STL codes
in schedules) and the missing defensive/special-teams TD recount were all fixed in danger-zone and
re-scored: DST diverging rows 500 → 303 → 127, with no regressions. Of the 127 left, 79 points-allowed
rows are proven NFL.com source noise (inconsistent exclusion of defensive return TDs; our rule is
right 287/381 times) and about 48 are small one-offs. Deliberately left as they are. The 2026-06-02
diagnosis is kept below for the record.

Some DST box-score points under-render because nflverse team-defense stats are wrong upstream, not
because of the dashboard (which renders `PlayerStatsScored.total_points` verbatim — read-only seam).
Diagnosed 2026-06-02 on m2761 (2023 wk11): Cowboys DEF shows **24.0** vs NFL.com's **28.0**, off by
exactly 4.00. Root cause in `danger-zone/.../crawlers/nflverse/team_defense.py`:
`total_yards_allowed` is systematically inflated (crosses scoring brackets) and `def_sacks` slightly
undercounts. **Fix belongs in the pipeline:** correct the yards/sacks derivation, add the game to the
0.1-pt NFL.com scoring-verification gate, re-score + reload `data/fantasy.db` (AnalyticsCache
auto-invalidates on the new `pipeline_run_id`; no dashboard change). User chose diagnosis-only so far.
(See memory `dst-yards-sacks-pipeline-gap`. Distinct from fantasy *scoring* being end-to-end — this is
the underlying box-score stat detail.)

### ADP source coverage — FFC 2025 missing ☐ ⤴ (source-dependent; eventual, not forceable)
Re-checked 2026-12-10: `player_adp` still has no FFC rows for 2025 (FFC 2024 = 205; MFL and Sleeper
present for both years).

The draft **Market** lens (reach/value) blends FFC + MFL + Sleeper ADP. **FFC is the only source
carrying the full draft-week spread** (high/low/stdev, aggregated over late August — confirmed via
the API `meta.start_date`/`end_date`, e.g. 2024 = Aug 31–Sep 1). For **2025 it is absent at the
source**: `GET /api/v1/adp/ppr?teams=12&year=2025` returns *"No ADP data found"* while 2022/2023/2024/2026
all return data, and a `&date=` param does not bring it back. So the live DB has **no FFC row for
2025** (only MFL `PERIOD=DRAFT` whole-offseason aggregate + Sleeper), which is *why* an elite RB like
Bijan Robinson reads as a "reach" — the wide-window MFL average (≈4.6) lacks the FFC draft-week anchor
(≈1–2). MFL's relative date windows (`AUG15_NOW`) cannot be rewound for a past season (return empty),
so the gap can only be closed by **FFC republishing 2025**, which may happen eventually or not at all
— it is *not* achievable with immediate effort.
- **Action when possible (danger-zone):** re-pull FFC for all years (fills any gaps), and verify the
  reported MFL rate-limit truncation on the last ingest didn't drop rows. Capture FFC's
  `meta.start_date`/`end_date` so each season's ADP window is recorded.
- **Dashboard side is already handled, no wait:** the reach/value recalibration
  (`docs/archive/draft-market-reach-value-recalibration.md`) degrades gracefully and surfaces a quiet,
  data-driven "limited ADP coverage" note for any season blended **without** FFC (2025 today). If FFC
  restores 2025, a re-ingest backfills the season, the flag clears itself, and the reads sharpen with
  **no dashboard code change** (read-only seam).

### Resolved-upstream (no longer open) — for reference
F-50, F-51, F-52, F-53 are ☑ via the regen, and **F-54** (season-correct player NFL team) is ☑
(merged PR #51) — see `docs/archive/COMPLETED_WORK.md` §3, §5. Also ☑ since: F-06, F-27, F-37, F-49,
the DST gap (above), and 2010 `effective_week` (§5).

---

## 3. League-history expansion (next product slice, gated) ☐

The league-history slice is landed (archive §3). Its next expansion **consumes identity and rules
data**. Its former upstream gates (F-06, F-49, F-27) are ☑ as of 2026-12-10, so it is now gated only on
the per-season config ledger below:
- durable human manager overrides (F-06 ☑; only needed if raw attribution is ever disputed);
- roster-slot settings; full scoring-rule tables; playoff-format metadata (F-49 ☑);
- verified scoring-mismatch classification (F-27 ☑).

A per-season **config ledger** is the missing backbone: scoring rules, season length (1–13 → 1–14),
waiver → FAAB, and ownership all changed over time; switch-years TBD. The detailed setting-change
inventory feeding this is `docs/archive/seasons-league-changes-inventory.md`. Surface it on the
Rules & Eras page with concrete change details and honest `DataGap`s where a switch-year is unknown.
(See memories `league-settings-ledger`, `owner-vs-team-identity`.)

---

## 4. Open product decisions — deferred at defaults (reversible)

From `docs/10_OPEN_QUESTIONS.md`. All shipped at a sensible default and remain reversible.

| # | Decision | As-built default | Open? |
|---|----------|------------------|-------|
| Q8 | Keep-alive / run model | one-command (`make serve`); auto-start options provided but not installed | settled at default |
| Q9 | Caching aggressiveness | in-process only, keyed on `latest_pipeline_run_id`; no materialized table | open only if first-hit latency bites |
| Q10 | Theme toggle | dark-only; `tokens.css` ready for a light set but no UI toggle | settled 2026-06-08: keep dark-only |
| Q11 | Avatars / logos / photos | team logos streamed from the DB asset store (`GET /v1/teams/{id}/avatar`), monogram fallback; owner photos a true source gap | done 2026-06-08 |
| Q12 | Mobile priority | laptop-first responsive | settled 2026-06-08: keep laptop-first |
| Q13 | Exports / sharing | none | settled 2026-06-08: no exports |
| M4 | Sleeper-era potential points: show Sleeper's own `ppts` instead of the computed figure? (review `docs/reviews/2026-12-sleeper-era-review.md` M4) | computed for every era; Sleeper's figure is a cross-check in the tooltip; note is direction-neutral (#162) | settled 2026-12-10: no swap (cross-era consistency; `docs/plans/followups-2026-12.md` A1) |

---

## 5. Open items / deviations & known non-blockers

- ☑ **Phantom week-1-only teams** — repaired upstream (danger-zone `168dc25`, phantom
  franchise-duplicate teams). Verified 2026-12-10: exactly 12 teams in every season 2010–2026.
- ☑ **2010 transactions with no `effective_week`** — repaired upstream (danger-zone `a50e1df` derives
  the week from the date). Verified 2026-12-10: 0 non-draft 2010 rows lack a week; the earliest is
  week 1. This was the root of the 39 residual 2010 W2–W8 `DATA` roster-drift badges. Re-checked
  2026-12-10 over every 2010 box score on the live DB: **0** `DATA` badges remain.
- **League relevance = ever-rostered only** (not "ever scored"): the pipeline scores the whole NFL,
  so "scored" is not a league-relevance signal. Keep filters on roster presence.
- **Sleeper-era follow-ups (routed from D5–D8; none blocks the release).** Open ones only;
  "Power at playoff entry" in an in-progress season was fixed by c91c1cf ("Power so far").
  - ☑ (followups Track 1) division Potential column (D5); FAAB % of budget counts each team's
    mid-season credits, `is_move` deleted (D6); the `*` hint names snapshot-IR players (D7).
- **M3 playoff race follow-ups (2026-12-10).**
  - Upstream asks (seeding history, future-week pairings): tracked in §2.
  - M3-Q1: does Sleeper break 3+-team record ties by plain PF? Checked 2026-12-10 (through week 13
    of 14): a 4-way 8–5 tie holds seeds 3–6, and the captured bracket's round-1 pairings (3v6, 4v5)
    match plain PF order. Consistent, not conclusive: pairings don't fix 3-vs-4 order, and week 14
    is pending. Re-check once week 14 is final. The engine stays wins→PF.
  - ☑ Seeds on legacy brackets: the field is read from the bracket (6 teams / 2 byes). wins→PF seeds
    show only where they fit: 2010, 2012, 2016–2025. 2011 and 2013–2015 were seeded some other
    way (likely division winners) and stay unseeded.
  - The test fixture's decided bracket is seeded by points, not wins→PF, so its bracket shows
    no seeds (by design: seeds only when they fit the bracket structure).
  - ☑ The bye list is ordered by seed, else by team name.
- **F-49 `made_playoffs = None`** where a bracket can't be split honestly — intentional and permanent
  for those seasons (§2 F-49, ☑).

---

## 6. Housekeeping & baseline tech-debt

### 6.1 Conferences feature silently dead (functional bug; gate is green) ☑

PRs #63/#64 cleared the gate-red part of this debt (stale matchups-test assertions removed;
`conferences.py` mypy/ruff silenced via `type: ignore`; e2e/format debt fixed). **But the silencing
only fixed the types — the feature is still dead at runtime** (verified 2026-06-15).

- `analytics/conferences.py` imports `SeasonConference` and reads `Team.conference_id` — **neither
  exists in the Phase-1 ORM.** The `try/except` import-guard sets `_CONFERENCE_MODELS_AVAILABLE =
  False`, so **every** call to `season_conferences()` returns `available=false,
  reason="no_conferences_this_season"`, and `conference_map()` (consumed by `analytics/bracket.py`)
  returns `{}` — **for all seasons, including 2010–2019, which genuinely had conferences.**
- The data is reachable: `analytics/standings.py` (lines ~78–96) already reads the same `teams` /
  `season_conferences` tables via raw SQL and works (the approach PR #57 used for the standings-500
  fix):
  ```python
  text("SELECT team_id, conference_id FROM teams WHERE season_id = :sid")
  text("SELECT conference_id, name FROM season_conferences WHERE season_id = :sid")
  ```
- **Consumers to keep working:** route `GET /v1/seasons/{season_id}/conferences`
  (`api/routes/seasons.py`), and `analytics/bracket.py` imports `conference_map`.
- **Fix (dashboard-side, no upstream dependency):** rewrite `conference_map()` and the inline
  team→conference query in `season_conferences()` to `text()` raw SQL like `standings.py`; drop the
  `from ff_pipeline.repository.models import SeasonConference, Team` import and the
  `_CONFERENCE_MODELS_AVAILABLE` guard (keep a defensive `try/except` around the SQL). Keep the public
  function signatures unchanged. **Add a known-answer conferences test** (none exists today — `git grep
  -l conference -- tests/` returns nothing) so the feature cannot silently die again.
- **Resolution (2026-06-17):** the proposed raw-SQL repair was based on tables/columns absent from
  the live Phase 1 schema. `feature/bff-weekly-division-standings` instead commits and validates
  NFL.com's historical regular-standings divisions/ranks, maps through `teams.team_abbrev`, and
  returns an honest mapping gap on any mismatch. The endpoint now supports weekly division records
  and the Standings page renders complete historical division tables.

### 6.2 `pyproject.toml` git-fallback tag ☑

Bumped the documented git-source fallback example from `v1.0.0` to `v1.2.0` (earliest danger-zone tag
carrying the team/owner avatar columns the live DB needs) and the matching prose in
`docs/PHASE2_RUNBOOK.md` and `docs/00_SEAM.md`. The active source stays the editable path to
`../danger-zone`. Bump again whenever the live DB is regenerated from a newer pipeline release.

---

## 7. Questions to revisit at end of Phase 2 (before Phase 3)

From `docs/10_OPEN_QUESTIONS.md` — input-gathering, not blocking work:

- Which views did you actually use? Which planned ones went untouched?
- Did any analytics metric need a definition change once seen on real data?
- Is the in-process cache adequate, or do the big rollups want precomputation?
- Did the BFF stay a thin analytics layer, or is it creeping toward logic Phase 3 should own?
- What new views did you wish for while using it (the most valuable Phase-3 scope input)?

---

## Source docs feeding this aggregate

- `PROGRESS.md` — current-state snapshot
- `docs/reviews/2026-06-in-browser-review.md` — the 48-finding review (F-01–F-48); the canonical
  finding reference the UP program still cites
- `docs/handoffs/players-audit-danger-zone.md` — the F-25 upstream handoff (D1–D5)
- `docs/archive/COMPLETED_WORK.md` — everything already shipped
