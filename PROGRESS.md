# PROGRESS.md — dz-dashboard (Phase 2)

The single source of truth for "where we are." **Read this first every session** instead of
re-scanning `analytics/` and `web/`. Keep it short and current — update it at every checkpoint
and at the end of every milestone. This file is what makes the plan/build/verify split cheap.

How to use it (see `CLAUDE.md` + `.claude/skills/milestone-session`):
- At session start, read this, then the one `P{N}` row in `docs/09_ROADMAP.md`, then the plan
  (`docs/plans/P{N}-*.md`) if one exists. Stop there — don't browse the tree.
- At session end / checkpoint, update **Current state**, **Next**, and **Open items**.
- Aggregated history lives in `docs/archive/COMPLETED_WORK.md` (done) and `CHANGELOG.md`
  (reverse-chron passes); all remaining/open scope lives in `docs/ACTIVE_WORK.md`.

---

## Current state

**Next program: the Sleeper era (milestones D0–D8).** The league moved to Sleeper for 2026. Upstream
(danger-zone S1–S8) is **done and merged** (2026-11-09): capture, schema, identity, loader, scoring,
brackets/picks/status, and the source-neutral read surface in `ff_pipeline.repository.queries`.
**Start any Sleeper-era session with `docs/sleeper/00_UPSTREAM_STATE.md`**: it covers where the data
is, the exact helpers, capability semantics, 2026 row shapes, the decisions already made with the
user, and the dashboard hotspots that misbehave on 2026 rows. Then read `docs/sleeper/02` (milestones).
Key gating fact: **the live DB has no 2026 data yet.** Upstream loads it in one user-approved go-live,
after which 2026 is the default season everywhere. Take D0's legacy snapshots *before* that; build
D1–D3 on a 2026 DB copy.

**D3: DONE (2026-11-10), verified; PR to `dev` open.** Plan: `docs/plans/sleeper-d3-current-season.md`
(branch `feature/sleeper-d3-current-season`). Rule: the unfinished week is unscored (`00` §3).
- BFF: `analytics/game_state.py` is the one game/pending/idle/override rule, used by standings
  (+timeline, all-play), week matchups, box score (`week_pending`, `official_points_source`,
  `commissioner_override`, `slot_note`), team schedule/trend/roster, team transactions (failed
  claims dropped, own pick/FAAB leg as `trade_assets`), FAAB budget, records (`through_week` label;
  in-progress season left out of season-PF records), h2h, flag thresholds. `platform.week_state()`
  is the week-window helper. `GET /v1/seasons/current` (`analytics/current_season.py`) needs a played
  season, so the pre-go-live live DB answers `no_current_season`. Only the new route's golden added.
- SPA: Home `ThisWeek`, `DataAsOf` week qualifier, pending cards ("Awaiting final"), override note,
  points-source footnote (on every box score, so the legacy box-score visual baseline was refreshed),
  `*` bench-or-reserve hint, Standings/Records/team labels. Copy in `lib/platform.ts` + design system.
  Home's old Standings / Top-scorers cards now name the season they show (was "Season 2026" over 2017).
- e2e: new `sleeper` Playwright project on :8811 (`serve_e2e.py --mixed`, mixed-era fixture) with
  `e2e/sleeper.spec.ts` (Home → this week → box score; pending gap; standings/matchups). Full e2e
  18/18 after the baseline refresh. Visual click-through of 2026 done via screenshots.
- Deviations: `CurrentSeason` has no `data_as_of` (envelope `meta` has it); pending `is_winner`=false.
- Merged to `dev` (PR #130, 2026-11-10); branch deleted.

**D6: DONE (2026-11-10); merged to `dev` (PR #133).** Plan + as-built:
`docs/plans/sleeper-d6-transaction-market.md` (branch `feature/sleeper-d6-transaction-market`).
- `faab_market.py` (spend, biggest bids, bid wars, lost bids), `picks.py` (traded-pick ledger),
  grouped `trades` on team transactions; routes `/v1/seasons/{id}/faab-market`, `/v1/league/picks`.
- SPA: Team trade rows list every asset + Lost bids card; Stats "FAAB market" tab; Draft pick
  ledger card. Legacy shows the shared failed-bids gap.
- Open: market % of budget ignores mid-season credits; `is_move` still unused.
Merged to `dev` (PR #133, 2026-11-10); branch deleted.

**D8: DONE (2026-11-10); v0.5.0 RELEASED** (PR #135 → `dev`, PR #136 `dev → main`, tag `v0.5.0`),
before the live go-live per the user. Plan + as-built (walk table):
`docs/plans/sleeper-d8-consistency-release.md`. **The Sleeper program (D0–D8) is complete.**
~~**Next:** the upstream 2026 go-live, then re-walk 2026 on live data.~~ Both done 2026-11-10
(`ACTIVE_WORK.md` top item).

**v0.7.0 RELEASED (2026-12-10)**: M3 playoff race (#164) and the Sleeper-era review fixes
(#158–#162) promoted to `main`. See `CHANGELOG.md`.

**v0.6.2 RELEASED (2026-12-09)** with danger-zone v2.0.9: `uv.lock` on `ff-pipeline` 2.0.9 (#155).
See `CHANGELOG.md`.

**v0.6.1 RELEASED (2026-12-09)**: Sleeper-eligibility reserve-slot badges (#151) and the S5-D5
username-fallback test/baseline catch-up (#152) promoted to `main`. See `CHANGELOG.md`.

**v0.6.0 RELEASED (2026-12-09)** with danger-zone v2.0.8: Sleeper-first projections with labelled ESPN
gap-fill (#148) and per-row Sleeper projection availability (#144) promoted to `main`; `uv.lock` on
`ff-pipeline` 2.0.8. See `CHANGELOG.md`.

**v0.5.1 RELEASED (2026-11-10)** with danger-zone v2.0.3: the Home champion fix (#138) promoted to
`main`, `uv.lock` on `ff-pipeline` 2.0.3. Upstream now pulls weekly Sleeper projections (2026 box
scores show them). No schema change. See `CHANGELOG.md`.

**D7: DONE (2026-11-10); merged to `dev` (PR #134); branch deleted.** Plan + as-built: `docs/plans/sleeper-d7-player-status.md`.
- `analytics/status_timeline.py` (the existing `player_status.py` is the NFL.com classifier):
  nflverse weekly report first, Sleeper snapshot as of kickoff (7-day cutoff) as the fallback; used by
  the box score and week roster (`injury_source` / `injury_as_of`). `GET /v1/players/{id}/status`.
- SPA: Player detail Status card (`StatusTimeline.tsx`), badge tooltip names the snapshot source.
- Legacy parity: no golden regenerated (new keys only); live golden 1092/0. e2e 21/21.
- Open: `*` bench-or-reserve hint could use the Sleeper IR status. Next: D8.

**D5: DONE (2026-11-10); merged to `dev` (PR #132).** Plan + as-built:
`docs/plans/sleeper-d5-official-brackets.md` (branch `feature/sleeper-d5-official-brackets`).
- `analytics/brackets.py`: official Sleeper brackets in the existing `/bracket` shape (+`source`,
  `is_provisional`, game `placement` / `week_pending`, nullable `matchup_id`). Legacy stays derived
  with a provenance note. The classifier and Sacko read official brackets for Sleeper (the derived
  rule picked the wrong Sacko on Sleeper's bracket shape).
- Potential points on Standings (computed for every era + Sleeper `ppts` cross-check, uncertain
  `bench_or_reserve` weeks noted). Efficiency no longer counts the unfinished week.
- Official divisions supported (`division_source`); `not_used` renders nothing.
- New fixture: `decided_db_path` / `decided_client` (fully decided 6+6 playoff in weeks 6–8).
- Open: 2010–2019 divisions view lacks Potential; Playoffs visual baseline → D8.

**D4: DONE (2026-11-10); merged to `dev` (PR #131).** Plan + as-built:
`docs/plans/sleeper-d4-cross-era-aggregation.md` (branch `feature/sleeper-d4-cross-era-aggregation`).
- `analytics/aggregation.py`: counted/partial seasons, scoring eras (contiguous identical stored
  rules; rule-less season = no era), `is_move`, `pct_of_budget`, `normalize_within_season`,
  `aggregation_note` / `partial_note`.
- Unfinished-week leaks fixed in stories, weekly scores and owner consistency; a differential test
  (rewrite week-9 live scores, every route must be byte-identical) guards all routes.
- `aggregation_note` on every cross-season payload (null on legacy); `scoring_era` +
  `scoring_era_count` on records and stories; `draft_type` on the draft board. SPA note line +
  era badge + draft-type label, copy in `lib/platform.ts`.
- No legacy value moved: both parity suites green with no regeneration; live golden 1092/0.
- Live eras: 2010 | 2011–2025 (+2026 at go-live), not the plan's four (see the as-built note).
- `is_move` / `pct_of_budget` have no consumer yet; D6 (transaction market) is the first.
Next: D5.

**D2: BUILT (2026-11-10), gate green; merged (PR #129).** Plan + as-built:
`docs/plans/sleeper-d2-source-neutral-points.md`. `analytics/scoring.py` now aliases the upstream
`queries.authoritative_week_points_expr` / `official_slot_points_expr`; `official_points_from_extra`
is the one dict-side mirror (box score, team weekly, player weekly), pinned to the SQL helper by a
test. Records' best player week uses the shared helper. No contract change; live golden 1092/0.
D3 follow-ups found here:
- the box score gates on `seasons_scored`, so an un-rescored Sleeper season shows
  `season_unscored` even though `platform_points` exist. This is by design (`01` §7: `is_scored`
  stays the gate; the go-live rescore sets it);
- a commissioner override makes `total_score` (`custom_points`) differ from the starters' sum
  (`points_official`) with no explanation shown.

**D1: BUILT and merged (PR #127).** Plan + as-built:
`docs/plans/sleeper-d1-provenance-capabilities.md`. The user's decisions:
- season-level payloads only;
- no Sleeper usernames;
- the platform change shows before 2026 has games, approved as one live-golden change (the
  `/v1/league/eras` entry).

New golden tools: `scripts/snapshot_legacy_payloads.py --accept URL` and
`DZ_UPDATE_GOLDEN=new`. The visual click-through is still open (no browser in the build session).

**D0: DONE (2026-11-10, PR #126 merged).** Plan:
`docs/plans/sleeper-d0-golden-snapshots.md`. Branch: `feature/sleeper-d0-golden-snapshots`.
- **Live golden:** `data/golden/fantasy-golden-20261110.db` (gitignored, read-only). It's a frozen
  copy of upstream's pre-go-live backup, per the user. It has 1,091 requests across every `/v1`
  route for 2010/2013/2016/2020/2024/2025. The JSON is in `data/golden/live/` (gitignored, real
  names); the hashes are in `tests/golden/live_manifest.json` (committed, name-free). Check with
  `uv run python scripts/snapshot_legacy_payloads.py --check` (0 failing), or run
  `test_live_legacy_parity`, which skips on machines without the DB.
- **Fixture golden (CI):** 333 requests under `tests/golden/fixture/`, written from the legacy-only
  fixture. They hold on it, and the 254 pinned ones still hold with a Sleeper 2026 season loaded.
- **Mixed-era fixture:** `tests/sleeper_fixture.py` (`mixed_era_db_path` / `mixed_client`). It
  loads upstream's pseudonymized Sleeper fixtures through the packaged loader, with 4 owners
  shared with the legacy fixture. It covers every `01` §8 scenario, asserted in
  `tests/test_mixed_era_fixture.py`. A commissioner move is the one overlay the builder adds.
- **Every later milestone:** both parity tests must stay green. An intentional legacy change
  needs the user's approval, then a regenerate (`DZ_UPDATE_GOLDEN=1 ... -k write_fixture_golden`
  / `--write`).
- The live 2026 go-live is **held until D0–D3** (user, 2026-11-10). Upstream `migrate up` is done
  and the 2026 rules are signed off.

**Status reconcile (2026-11-09):** every branch the paragraphs below call "in flight",
"uncommitted" or "ready to PR" is merged to `dev` (checked against the merge log through PR #122,
the league-name scrub + CI fix), and `main` is at **v0.4.0** (not v0.2.0 as below). The prose below
is history, not open work.

**The dashboard application is functionally complete and fully merged.** All P0–P12 milestones, all
P1–P6 review fix-passes, and every post-roadmap product slice are merged to `dev`; `dev` was
promoted to `main` at **v0.2.0** (2026-06-15). The work merged to `dev` since v0.2.0 (PRs #72–#94,
below) awaits the next `dev → main` promotion.

**Insights Lab (`feature/insights-lab-v0`, committed 2026-06-27).** First non-viz "discovery engine"
example, the text-first sibling to the Viz Lab: `analytics/insights.py` insight-primitive library
(`schedule_luck` reuses the xW/all-play keystone; `draft_market` reuses the recalibrated ADP axis)
where analytics computes structured *facts* (with provenance + a data-quality confidence) and a
narrator only arranges them into prose — the same "no math in the presenter" seam as the SPA, so an
LLM narration/selection layer can drop in later with facts unchanged. A primitive returns `None` on a
data gap (absent insight, never fabricated). Served at `/v1/lab/insights/{season_id}` (lab-namespaced),
surfaced as text insight cards at `/lab/insights`, a second "Insights Lab" entry beside "Viz Lab" under
the Lab nav divider. Plan: `docs/plans/insights-lab-v0.md`. **Recovery note:** this half had been
`git reset` out of the working tree before the resume session (only the viz half was committed first);
recovered from the dangling commit and re-committed. Full gate green (BE 494 pytest + ruff/format/mypy;
FE typecheck + 210; client regenerated for the lab route); BFF live click-through done. Ready to PR to `dev`.

**In flight:** `feature/championship-consolation-sacko` (cut from `dev`) — a shared postseason
classifier (`bracket.postseason_classification`) that tags every postseason game
championship/playoff/consolation and derives the **Sacko** (toilet-bowl loser). Consolation games no
longer count as true playoff in rivalries/records/`made_playoffs`; the championship game carries its
own flag/badge everywhere a playoff badge showed; the Sacko (💩) is surfaced on owner/team/records/
league-history/hardware. Schema + client regenerated. Full gate green (backend 459; FE typecheck +
194). Plan: `docs/plans/championship-flag-consolation-sacko.md`. Ready to commit + PR to `dev`.

**Prior in flight:** `feature/bonus-scoring-fidelity` — bonus-scoring fidelity, both layers (uncommitted).
*BFF (full):* new `analytics/scoring.py` centralises `authoritative_week_points()` =
`coalesce(nfl_com_points, total_points)` + `rostered_ever()`; applied to Stats top-scorers (moved out of
Phase-1 `queries` — no gen:api drift), season-totals, player insights, matchup monster-game flag, draft
impact (records was already compliant). Backend 452 pass, ruff/mypy clean, FE typecheck+test green, no
contract drift. *Upstream (offensive class, applied to the live DB):* the rules were already correct —
the real gap was 2010–2024 raw rows missing PBP-derived long-TD keys. `danger-zone/scripts/
backfill_long_td_bonus.py` merged them + re-scored → Vick 2010 wk10 = 63.32. Then
`backfill_fumbles_lost.py` fixed the offensive over-count class (nflverse weekly `fumbles_lost`=0 where
PBP shows a lost fumble → seeded -2 penalty never applied): offensive negatives 124→36. Combined
total diverging rostered rows **2635→574** (backups `data/fantasy.db.bak-prelongtd-*`,
`-prefumble-*`). *DST relocation join (2026-06-23, danger-zone `ea93b01`):* the schedule frame
keeps relocated franchises' **era** codes (SD/OAK/STL) while team-stats/pbp use **current** codes
(LAC/LV/LA), so the opponent join in `team_defense.py` silently dropped points_allowed/yards/sacks
for those games. Fixed by folding every frame's code through `nfl_teams.canonical_franchise` +
`scripts/backfill_dst_relocation_stats.py` re-ingest/re-score: **DST diverging 500→303**, total
diverging rostered rows **574→368** (backup `data/fantasy.db.bak-predst-reloc-*`; Vick 63.32
preserved). *DST missing-TD recount (2026-06-23, danger-zone `4677d10`):* nflverse's `def_tds`/
`special_teams_tds` columns undercount real return/recovery TDs, so `team_defense.py` now recounts
from play-by-play — `play_type` (kickoff/punt/field_goal) drives the special-teams half so
kickoff-return TDs (which carry `td_team==posteam`) aren't dropped, `td_team!=posteam` drives the
defensive half, and the count only ever *raises* the total. Validated on a DB copy (full re-ingest +
rescore, row-by-row diff): **DST diverging 303→127**, the whole TD (155) + TD_or_PA (21) classes
resolved, **0 regressions / 0 worsened**, then applied to the live DB. Remaining upstream:
**127 DEF/DST rows** — 79 points-allowed bracket-boundary (proven false-positives; changing PA breaks
correct rows like GB 2020 wk6, deliberately untouched) + ~48 small one-off residuals. See
`docs/plans/bonus-scoring-fidelity.md` §Resolution addendum (2026-06-23 DST).

**Prior in flight:** `feature/records-accuracy` — corrects the Records book against the post-fidelity data.
"Best player week" now uses authoritative `nfl_com_points` over **started** roster rows (Doug Martin
2012 wk9, not a whole-NFL reconstruction max), and the matchup records (blowout/narrowest/highest-
scoring) carry both sides' season-correct names. See CHANGELOG 2026-06-22. Gate green.

**Merged since v0.2.0 (PRs #72–#94)** — reverse-chronological, prose detail in `CHANGELOG.md` /
`docs/archive/COMPLETED_WORK.md`:

- **#94** 2022 Hamlin no-contest championship resolution — box score branches on the upstream
  `hamlin_substitute` flag (wk17-partial + wk19), matchup `resolution_note` banner, curated
  `league_event` in the timeline. Corrected champion = Team 135 (see memory
  `hamlin-2022-championship-anomaly`).
- **#90–#93** FAAB suite — bid capture surfaced (`$0` = real free claim; `"$X FAAB"` pill), then the
  weekly **remaining-budget** view (`team_faab_budget()`, `/v1/teams/{id}/faab-budget`,
  `FaabBudgetCard`): $100 base + parsed mid-season credits, reproduces the 2022 +$37 refund.
- **#85–#89** draft suite — genuine-zero classification, opportunity-cost-weighted **draft impact**
  composite (`analytics/weighting.py`), integrity follow-up (canonical-identity scoring), query
  perf (cold ~24k q → ~167 q via cached history sweep + batched identity), fantasy-position taxonomy.
- **#82–#84** matchup superlative flags (60-pt blowout threshold), source player-identity integrity
  exposure, and **BFF-owned weekly historical division standings** (supersedes the dead conferences
  feature for 2010–2019).
- **#77–#81** Data Integrity & Coverage program (`/v1/meta/coverage`, self-explaining projection
  gaps, identity-split detection), handoffs, DATA roster-drift false-positive cleanup, visual
  baseline refresh.
- **#72–#79** CI prune fix, player context/status-drift guards, power-into-Standings lens,
  `/seasons`+`/rules` → one **Timeline** space, Teams nav + team-page refinements.

**In flight:** `feature/rivalries-active-focus` (uncommitted) — `/rivalries` insight bands made
active-manager-focused. Fixed the dead-even bug (balance-first + `MIN_DEAD_EVEN_GAMES` gate, was
volume-first), added owner-prominence ordering via `common.owner_prominence_map`, ranked top-5
`most_played`/`dead_even` lists, qualified-first nemesis/victim with `*_departed` secondaries, and
streak `from_matchup_id`→`last_matchup_id` deep-links. Single-game records stay pure all-time.
Bands are `extra="allow"` (no contract change). Gate green (459 BE / 193 FE, ruff/mypy clean);
e2e not re-run. See `CHANGELOG.md` 2026-06-24.

**feature/manager-week-relative-profile:** manager profile scoring card now uses a week-relative
tendency profile instead of a raw weekly-stdev median split. The BFF adds ceiling/floor/above-median
rates, average weekly rank, volatility, and narrower labels (`true boom/bust` only for real
two-sided volatility). Live DB distribution: 0 true boom/bust; labels spread across balanced scorer
/ floor risk / ceiling scorer / uphill scorer / volatile scorer. Gate green (477 BE / 197 FE,
ruff/mypy clean); e2e not re-run.

The aggregate of all finished work is `docs/archive/COMPLETED_WORK.md`; the reverse-chron pass
history is `CHANGELOG.md`; the remaining open scope is `docs/ACTIVE_WORK.md`.

## Next

**M3 playoff race: BUILT + gate green (2026-12-10)** on `feature/sleeper-m3-playoff-race` (stacked on
the plan PR #163). Plan + as-built: `docs/plans/sleeper-m3-playoff-race.md` (§8).
- `analytics/playoff_race.py`: seeds, sound badges (exact enumeration incl. ties / bounds), clarity
  gate `race_phase`, scenarios = prime implicants over results + PF atoms, seeded plausibility.
  Wired via `compute_standings(..., race=True, scenarios=True)` (route only); bracket seeds via
  `brackets.seeds_match_bracket`; `platform.playoff_field_size`.
- SPA: Seed column, badges, playoff line, race footnote, Early look, Playoff Scenarios panel;
  bracket `(n) Team`. Copy in `lib/platform.ts`; components in `features/standings/PlayoffRace.tsx`.
- Gate: pytest 684, ruff, mypy, no contract drift, format, tsc, vitest 268, e2e 27/27 (the
  sleeper-standings baseline was refreshed). Live 2026 checked: exact/open, matches Sleeper.
- Next: PR → `dev` (after #163 merges or together), ideally before the 2026-12-16 capture.
Review fixes #158–#162 are merged; their plan is archived at `docs/archive/sleeper-era-review-fixes.md`.
Remaining from the review: optional `feature/review-polish` (L2, L4), L7–L9.

**Sleeper era D0 — mixed-era fixture + legacy golden snapshots** (`docs/sleeper/02` §D0, `00` §7).
PLAN session first (`docs/plans/sleeper-d0-*.md`). Settled with the user (2026-11-09): **tests may
build the mixed-era fixture with upstream `ff_pipeline` loaders** (`00` §7); `src/` stays read-only.
Then D1 → D2 → D3 on a 2026 copy, then ask upstream for the go-live.

Earlier direction (still valid, lower priority than the Sleeper era):

**New strategic direction — Phase 2½ "The Resonance Leg"** (charter: `docs/PHASE2_5_RESONANCE.md`,
2026-06-26). The dashboard is correct/complete (the "museum") but thin on resonance (the
"barroom"): the whole frontend viz layer is `chartTheme.ts` + `rankflow.ts` + one component. The
leg turns the archive into a storyteller for the league's ~12–20 members — audience/niche/6
principles + a fantasy-literate **signature-metrics** vocabulary (xW/all-play, Lineup Efficiency,
era-adjusted scoring, value-over-ADP…) and a tailored **visualization grammar**, scored under
Relive/Reckon/Reveal. The charter is explicitly a **guide, not a must-build list** (out-of-the-box
ideas expand the frame). Not Phase 3 (no edge/prediction). See memory `resonance-leg-direction`.

**Build #1 — BUILT, uncommitted: Career Legacy-Spine + Viz Lab** (`docs/plans/resonance-legacy-spine.md`).
New `LegacySpine` primitive in `web/src/charts/` — a per-manager career finish-position line
(reversed-rank axis, gold = champion / red = Sacko markers, null finish = honest gap never 0),
establishing the marker grammar the leg reuses. Marker colors centralized in `chartTheme.ts`
(`gold`/`loss`/`win`). It **replaces** the Manager Profile's generic rank-trajectory `RankFlow`
(`/trajectory` fetch dropped; spine reads the already-fetched `/owners/{id}/seasons`). **Pure
frontend, zero backend → no `gen:api` drift.** Also added a **Viz Lab** holding space
(`web/src/features/lab/VizLabPage.tsx`, route `/lab`, new "Lab" nav section in `AppShell`) to host
spun-out viz until they find a permanent home — inaugural exhibit is the Legacy Spine with a manager
picker. Gate green: typecheck clean, **202 FE tests pass** (no `lint` script wired in repo; no
ESLint config — CLAUDE.md's `npm run lint` is stale). **Committed** on `feature/insights-lab-v0`
(2026-06-27); interactive browser click-through of the new FE views still pending before PR to `dev`.
(Charter's "viz layer is empty" premise was corrected in-doc: `web/src/charts/` already shipped
`LineTrend`/`BarCompare`/`StackedBreakdown`/`RankFlow`/`Heatmap`/`ScatterQuadrant`; the gap is novel
chart *types* + resonant metrics + a consistent grammar, not "no charts.")

**Builds #2–#7 — BUILT, uncommitted** (`docs/plans/resonance-viz-suite.md`). New chart primitives
in `web/src/charts/`: `DivergingBars`, `StreamArea`, `Beeswarm`, `MarginLine`, `MetricScatter` +
`RankFlow` marker/animate upgrade. Landings:
- **#2 Luck bars** → Standings "Robbed & Blessed" card (pure FE on `/standings/insights`).
- **#3 rank-race** → Standings timeline gains gold-champion/red-Sacko end-markers + one-shot animate
  (`SeriesDef.marker`, `toRankFlow(markers)`), pure FE.
- **#4 dynasty stream**, **#5 weekly beeswarm**, **#7 efficiency scatter** → new **Viz Lab** exhibits.
- **#6 rivalry margin line** → Pairwise page (`MarginLine`).
Backend additions: `analytics/weekly_scores.py` + `/v1/seasons/{id}/weekly-scores`;
`HeadToHead.meetings[]` (+ `H2HMeeting` score/championship fields) in `head_to_head.py`;
`analytics/efficiency.py` + `/v1/seasons/{id}/efficiency` (reuses `matchups._team_box`, season-scoped/
bounded). **Key fact:** xW/all-play keystone was already computed in `/standings/insights` (so #2 was
pure FE). Client regenerated (intentional drift). Gate green: **BE 487 pytest + ruff/format/mypy
clean; FE typecheck + 208 tests**; new backend tests in `tests/test_resonance_viz.py` (weekly scores,
efficiency = hand-solved 113/126) + h2h meetings. **Committed** on `feature/insights-lab-v0`
(2026-06-27); re-verified gate green + BFF smoke-tested (`/weekly-scores`, `/efficiency` → 200 with
sane data) on resume. Interactive browser click-through of the new FE views still pending before PR.

**Planned, not started — Bonus-scoring fidelity.** Stats Top Scorers (and Home, Season Totals, player
Insights, draft impact, monster-game flag) drift because `player_stats_scored.total_points` omits NFL.com
scoring bonuses league-wide (Vick 2010 wk10 reads 58.32 vs the correct 63.32). Full diagnosis, owner
decisions, and cold-start build anchors are in **`docs/plans/bonus-scoring-fidelity.md`** (the open
validation half of F-27). Start a fresh BUILD session from that plan: step 1 is the BFF interim — move
`top_scorers` into `analytics/stats.py` with `coalesce(nfl_com_points, total_points)` + a rostered-ever
view filter so the canary reads 63.32. See memory `bonus-scoring-fidelity`.

Otherwise, no open dashboard work. All remaining items are tracked in **`docs/ACTIVE_WORK.md`**; in
priority order:

1. **The UP (upstream / `../danger-zone`) program** — Phase-1 data/research, not dashboard PRs:
   F-49 playoff/consolation metadata, F-27 reconstructed-scoring trust check, F-25 player-identity
   residuals (D1/D2/D3/D4), F-37 richer exact-transaction tier, and F-06 ownership succession
   (⊘ blocked — needs a source ledger you supply). `docs/ACTIVE_WORK.md` §2. *(The Data Integrity &
   Coverage program — dashboard Units A/D and upstream Units B/C/E — is complete and merged, #77.)*
2. **League-history expansion** (dashboard, last) — gated on the UP outputs (per-season config
   ledger). `docs/ACTIVE_WORK.md` §3.
3. **Phase 3** — early brainstorm only (NL "league historian" over an insight-primitive library);
   kept as a local working note, not committed and not a milestone. A PLAN session promotes it if
   chosen.

## Open items / deviations

- **Historical divisions repaired and verified (merged #82).** The presumed Phase 1 conference
  tables/columns do not exist in the live schema; the dashboard now owns the reviewed source
  artifact and returns exact weekly division tables. This closes the old "conferences feature
  silently dead" debt (former OPEN_QUESTIONS N6 / ACTIVE_WORK §6.1).
- **Phantom week-1-only teams (identity artifact).** 1–2 phantom week-1-only teams per season with
  duplicate/garbled names, present 2010–2018 and absent 2019/2023/2025. Separate from the repaired
  F-53 roster-churn corruption; belongs with owner/team-identity research (F-06).
- **2010 in-season transaction log starts at W6 (upstream gap).** 2010 has draft txns (W0) but
  the first add/drop/lineup/trade/waiver row is W6 — weeks 1–5 were never ingested. Effect on the
  dashboard: 39 box-score rows (2010 W2–W8) still carry the per-player `DATA` "roster drift" badge
  because their history-snapshot team membership has no corroborating acquisition txn before W6.
  The roster side is correct; the badge is honest-but-noisy on a known-incomplete window. Resolution
  pending upstream: backfill 2010 W1–W5 transactions in `../danger-zone`, or (dashboard) treat a
  season whose earliest non-draft txn week > 1 as a coverage gap and suppress the per-player badge
  there. Left flagged this pass per the investigation that landed `feature/player-flag-data-gap-cleanup`.
- **F-49 `made_playoffs = None`** where a bracket can't be inferred honestly — intentional until
  upstream playoff/consolation metadata lands (see `docs/ACTIVE_WORK.md` §2 F-49).
- **League relevance = ever-rostered only** (not "ever scored"): the pipeline scores the whole NFL,
  so "scored" is not a league-relevance signal.

---

## Milestone tracker (P0–P12, from docs/09_ROADMAP.md)

| # | Milestone | Status | Notes |
|---|-----------|--------|-------|
| P0 | Prereqs & data-readiness gate | ☑ | data coverage note (`docs/03_DATA_ACCESS.md`) |
| P1 | BFF bootstrap (`/health`, `/v1/meta`, cache) | ☑ | `test_p1_bootstrap.py` |
| P2 | Analytics core + endpoints (standings, owners, h2h, records, players) | ☑ | fixture DB + known answers |
| P3 | Frontend bootstrap + design system | ☑ | tokens, primitives, gen:api drift check |
| P4 | Home + Standings + Manager profile | ☑ | + managers index/profile |
| P5 | Matchups + Box score (optimal lineup) | ☑ | authoritative NFL.com points |
| P6 | Rivalries + Records book | ☑ | deep-links to source matchup |
| P7 | Players + Stats explorer + Team page | ☑ | + players data-honesty audit |
| P8 | Draft views | ☑ | gap-label seasons w/o drafts |
| P9 | Power ranking + timelines | ☑ | shared chart wrappers |
| P10 | Global search + coverage/about + gap polish | ☑ | no fake zeros anywhere |
| P11 | Operations + docs + e2e/visual-regression | ☑ | Makefile/RUNBOOK/e2e + visual baselines in CI |
| P12 | Player injury reports (Phase 1 + BFF + UI) | ☑ | Phase-1 upstream + BFF/UI merged (PR #53) |

Status key: ☐ todo · ◐ in progress · ☑ done.
