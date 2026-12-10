# 09 — Roadmap

Milestone-by-milestone build order for Phase 2. As in Phase 1, each milestone is a coherent
unit of work (roughly a Claude Code session), produces something testable, and depends only
on earlier milestones. Two ordering rules are deliberate:

- **Analytics before UI for any given feature** (the BFF metric + its test land before the
  view that renders it), so the frontend always renders a tested, correct number.
- **Design system before pages** (M3 before M5+), so views are composed from durable parts.

## Milestone summary

**As-built status (2026-06-22):** P0–P12 are all complete and merged to `dev`. `dev` was promoted
to `main` at **v0.2.0** (2026-06-15); the post-v0.2.0 wave (PRs #72–#94) awaits the next promotion.
P11 includes Makefile/runbook, `make dev`/`make serve`, CI jobs, e2e journeys, a visual-regression
spec, committed Chromium/Linux screenshot baselines, and the visual spec in CI. **P12** (player
injury reports: Phase-1 table upstream + BFF/UI badge) merged as PR #53. **There are no open
dashboard feature branches.**

**Post-roadmap slices — all merged.** Beyond P0–P12, the following shipped and are archived in
`docs/archive/COMPLETED_WORK.md` / `CHANGELOG.md`:
- **League history** (`analytics/league_history.py` + `historical_team_names.py`, the
  `/v1/league/*` endpoints) and the **Timeline** space (`/seasons`+`/rules` merged, #79) + About
  Data nav.
- **Season-aware team names**, **player zero-week fix**, **records season-correct champion**,
  **team avatars (Q11)**, **commissioner history**, **season-correct player NFL team** (F-54, #51).
- **Playoffs/Bracket** (F2.3): caveated endpoint → true bracket visualization (#55) → split
  championship/consolation brackets (#60); **Power folded into Standings** as a `?lens=power` toggle
  + Playoffs power-entry snapshot (#78).
- **Rivalry insight bands** (#61), **tiered league-changes classifier** (#62), **injury enrichment**
  (#65), **engagement / rivalries-strength** (#66).
- **Data Integrity & Coverage program** (`/v1/meta/coverage`, self-explaining projection gaps,
  identity-split detection; #77) + DATA roster-drift / status-drift guards (#73–#75).
- **Weekly historical division standings** (#82, supersedes the dead conferences feature for
  2010–2019), **matchup superlative flags** (#83), **source player-identity integrity** (#84).
- **Teams nav + team-page refinements** (#80), the **draft suite** (genuine-zero, draft-impact,
  perf, taxonomy — #85–#89), the **FAAB suite** (bids + weekly remaining-budget — #90–#93), and the
  **2022 Hamlin no-contest championship resolution** (#94).

| # | Milestone | Est. | Deliverable |
|---|-----------|------|-------------|
| P0 | Prereqs & data-readiness gate | 0.5–1 hr | Phase 1 reconstruction complete & verified; data coverage confirmed |
| P1 | BFF bootstrap | 1–2 hr | `ff_dashboard` package, settings, read-only DB reuse, `/health` + `/v1/meta` |
| P2 | Analytics core + endpoints (data-ready) | 3–4 hr | standings, owners-career, records, players, h2h — metrics + tests + endpoints |
| P3 | Frontend bootstrap + design system | 3–4 hr | Vite/React/TS app, tokens, primitives, charts, generated client, app shell |
| P4 | Home + Standings + Manager profile | 3–4 hr | first end-to-end vertical slice (data → API → screen) |
| P5 | Matchups + Box score (+ optimal lineup) | 3–4 hr | the richest view; depends on reconstruction |
| P6 | Rivalries + Records book | 2–3 hr | the league's emotional core |
| P7 | Players + Stats explorer + Team page | 3–4 hr | exploration depth |
| P8 | Draft views | 2 hr | draft board + value |
| P9 | Power ranking + standings/power timelines | 2 hr | the chart-heavy comparative views |
| P10 | Global search + coverage/about + gap polish | 2 hr | cross-cutting UX; honesty affordances everywhere |
| P11 | Operations + docs + e2e/visual-regression pass | 2–3 hr | one-command run, RUNBOOK, full test gate |
| P12 | Player injury reports (Phase 1 + BFF + UI) | 2–3 hr | weekly injury designation + body part on box score; Phase 1 new table + backfill + BFF endpoint change + frontend badge |

**Total:** ~30–35 hours of focused work with Claude Code; expect 2–3 weeks part-time. Heavier
than Phase 1's backend-only effort because there are two domains plus a contract seam.

---

## P0 — Prerequisites & data-readiness gate

**Goal:** confirm the data Phase 2 assumes actually exists before building views on it.

**Tasks:**
- Confirm Phase 1 `ff-pipeline reconstruct --start 2010 --end 2025` has completed and
  `verify --sweep` meets the Phase 1 bar (this was item C5 pending at handoff).
- Confirm `ff-pipeline serve` / DB path; capture `DATABASE_URL`.
- Snapshot the DB coverage: which seasons have scored rows, standings, lineups, matchups.

**Done when:** a one-paragraph data-readiness note exists; the coverage matches
`03_DATA_ACCESS.md`. If reconstruction is *not* done, P1–P4 (which lean on already-solid
data: players, stats, owner records) can still proceed; P5 waits.

## P1 — BFF bootstrap

**Goal:** the analytics service exists, reads the DB read-only, and reports coverage.

**Tasks:**
- Create `src/ff_dashboard/` per `02_ARCHITECTURE.md`; add to the same `pyproject.toml`
  (new optional deps minimal — FastAPI/uvicorn already present from Phase 1).
- `settings.py` (DB path, host/port, cache TTL); `api/main.py` app factory; `deps.py`
  reusing `ff_pipeline.repository` sessions in **read-only / WAL** mode.
- Reuse Phase 1's envelope + error handlers by importing them (`build_meta` from
  `ff_pipeline.api._meta`, `install_error_handlers` from `ff_pipeline.api.errors`) — no local
  copies, so the shapes stay identical to Phase 1.
- Implement `GET /health` and `GET /v1/meta` (coverage from `pipeline_runs` + table probes).
- `cache.py` keyed on latest `pipeline_run_id`.
- CLI/entrypoint: `dz-dashboard serve` (or a `[project.scripts]` entry).

**Done when:** `dz-dashboard serve` runs; `/health` is 200; `/v1/meta` reports real coverage;
mypy/ruff/pytest green; opening another reader while a (simulated) writer holds the file does
not error.

## P2 — Analytics core + endpoints (data-ready metrics)

**Goal:** the metrics that depend only on solid data, fully tested.

**Tasks:**
- Build the **fixture database** in `conftest.py` (see `08_TESTING_STRATEGY.md`).
- Implement + unit-test: `analytics/standings.py`, `analytics/owners.py`,
  `analytics/head_to_head.py`, `analytics/records.py` (record-only parts),
  `analytics/players.py`.
- Wire their endpoints: seasons/standings (+timeline), owners (career/seasons/trajectory/
  h2h/rivalry-matrix), records, players/stats.
- Contract tests for each endpoint; gap-behavior tests.

**Done when:** every metric has a unit test against known answers; every endpoint has a
contract test; coverage high on `analytics/`.

## P3 — Frontend bootstrap + design system

**Goal:** the SPA skeleton and the durable component layer.

**Tasks:**
- Scaffold `web/` (Vite + React + TS + Tailwind); wire QueryClient, Router, Theme provider.
- `design-system/tokens.css` (the tokens from `06_DESIGN_SYSTEM.md`); pick the two fonts
  (NOT Inter).
- Build the primitive inventory + `charts/` wrappers + `chartTheme.ts`.
- Generate the API client from `/openapi.json` (`npm run gen:api`); add the drift check.
- Build the **app shell** (top bar, season switcher, left nav, global-search placeholder,
  data-as-of indicator).
- Component tests for primitives incl. `DataGap`.

**Done when:** `npm run dev` serves the shell with working nav/season-switcher; primitives are
tested; the generated client typechecks against the live BFF schema.

## P4 — Home + Standings + Manager profile (first vertical slice)

**Goal:** prove the whole pipe end-to-end on three real pages.

**Tasks:**
- Home (composed client-side from standings/records/power — no `/v1/home` endpoint),
  Standings (+timeline chart + week-stepper), Manager profile
  (career header, trophy case, season table, trajectory chart).
- Feature tests with MSW; one e2e (land → standings).

**Done when:** the three pages render real data from the BFF; deep links work; loading/empty/
error states present; e2e green.

> **Build outcome:** Home + Standings shipped first; the **Managers index** and **Manager
> profile** were composed later on `feature/managers-page` (career leaderboard + per-owner
> dossier: header, trophy case, trajectory chart, season table, rivalry snapshot), closing the
> last outstanding P4 view. The owner endpoints were already built and tested.

## P5 — Matchups + Box score

**Goal:** the richest data view. **Depends on P0 reconstruction.**

**Tasks:**
- `analytics/matchups.py`: box-score enrichment, **optimal lineup / points-left-on-bench**,
  projection-vs-actual — with thorough unit tests (the optimal-lineup solver especially).
- Endpoints: week matchups, box-score.
- Views: week matchups grid (+week-stepper), box score (two-column lineups, expandable
  `StackedBreakdown` per player, totals/bench/left-on-bench `Stat`s).
- DST gaps and current/in-progress unscored-season handling via `DataGap`.

**Done when:** box score matches a hand-checked matchup to the decimal; gaps render honestly;
e2e (home → matchup → box score) green.

## P6 — Rivalries + Records book

**Goal:** the league's emotional core; high reuse, high delight.

**Tasks:**
- Rivalry matrix view (`Heatmap`) + pairwise page (already-built h2h endpoints).
- Records book page: superlative `Card`s with deep-links to source; championship/dynasty
  timeline; best/worst draft picks (draft records metric).
- e2e (records → click record → source matchup).

**Done when:** rivalry matrix and pairwise pages render; every record deep-links correctly.

## P7 — Players + Stats explorer + Team page

**Goal:** exploration depth.

**Tasks:**
- Player index (search/filter), player detail (scoring chart, ownership timeline,
  availability), stats explorer (top scorers, season totals), team page (roster-by-week,
  schedule, scoring trend, transactions).

**Done when:** search/filter work; player and team pages render with charts; availability gap
handled for non-current seasons.

## P8 — Draft views

**Goal:** draft board + value analysis.

**Tasks:** `analytics/draft.py` (board + pick value) + tests; draft board grid + value chart;
gap handling for seasons without captured drafts.

**Done when:** draft board renders for a covered season; steals/busts identified; gap seasons
labeled.

## P9 — Power ranking + timelines

**Goal:** the comparative, chart-heavy views.

**Tasks:** `analytics/power.py` + tests; power-ranking view + over-time `RankFlow`; integrate
into Home's "top movers." Standings-over-time already in P4; ensure both timelines share the
chart wrappers.

**Done when:** power ranking renders with its "how this is computed" explainer; timelines
animate once and read clearly.

**Post-roadmap relocation (2026-06-17):** `/power` was retired as a top-level space and folded
into **Standings** as a `?lens=power` toggle with a `WeekStepper` (any week, not just the last),
plus a read-only "Power at playoff entry" snapshot on the Playoffs page. `/power` redirects to
`/standings?lens=power`. The model math is unchanged; its explainer was reframed to be honest
that it is a points-dominant lens on the season, not a forecast.

## P10 — Global search + coverage/about + gap polish

**Goal:** cross-cutting UX and the honesty layer everywhere.

**Tasks:** `GET /v1/search` typeahead + the search UI; coverage/about page from `/v1/meta`
(incl. nflverse/Sleeper attribution); sweep every view for correct `DataGap` usage.

**Done when:** global search jumps to any entity; the coverage page is accurate; no view
renders a 0 where data is absent.

## P11 — Operations, docs, full test gate

**Goal:** the system runs itself for daily use and is documented.

**Tasks:**
- One-command up: `make dev` (BFF + Vite) for development; a documented "production-ish" local
  run (BFF via uvicorn + built static frontend served locally) for daily use.
- Decide/keep-alive story (cron `@reboot` or a user service) — mirror Phase 1 ops.
- `PHASE2_RUNBOOK.md` (start/stop, regenerate client, common breakages).
- Frontend README; update root README to describe Phase 2.
- Full e2e + visual-regression pass; CI green on both domains.

**Done when:** a fresh checkout + `uv sync` + `npm ci` + one command brings up a working
dashboard against the Phase 1 DB, with all tests green; PR `feature/* → dev`.

> **Build outcome:** the run/ops pieces shipped (`make dev`, `make serve`, runbook/README,
> CI, generated-client drift check, Playwright journeys, and visual-regression snapshots). The
> CI e2e job runs the full Playwright suite, including `web/e2e/visual.spec.ts`.

---

## P12 — Player injury reports (Phase 1 + BFF + UI) — ☑ SHIPPED (PR #53)

> **Build outcome:** Phase 1 `player_injury_reports` table + backfill landed upstream first;
> the Phase 2 half (BFF join in `analytics/matchups.py` adding `injury_status` /
> `injury_body_part`, the `BoxPlayer` schema fields, the regenerated client, and the inline
> `InjuryBadge` + tooltip reason in `BoxScorePage.tsx`) merged as PR #53. Box-score roster layout
> also gained IR/RES separation, game-status display, and projection-from-raw-stats (PRs #52/#53).

**Goal:** Surface per-player, per-week injury designation and body part on the box score so
"Out" becomes "Out · Knee" and "Questionable" is visible at a glance.

**Motivation:** The current box score only distinguishes "Bye" vs "Out" for zero-point players.
No finer-grained status (Questionable / Doubtful / Out / Suspended) or reason (body part) is
stored. `nflreadpy.load_injuries()` provides this data back to ~2009 via the weekly NFL injury
report, keyed by `gsis_id`.

**Tasks:**

Phase 1 — danger-zone repo (must land first):
- Add `player_injury_reports` table:
  `(report_id PK, player_id FK, season_year, week, game_type, report_status, report_primary_injury,
   report_secondary_injury, practice_status, date_modified, created_at, updated_at)`.
  Unique constraint on `(player_id, season_year, week, game_type)`.
- Add `nflverse_injury_runner.py` (mirrors `runner.py`) using `NflverseSource.load_injuries()`.
  Extend `NflverseSource` protocol with `load_injuries(seasons)`. Add `LiveNflverseSource`
  implementation calling `nflreadpy.load_injuries(seasons)`.
- Backfill all seasons in `ff_pipeline` DB (2009–present) via CLI command or a one-time script.
- Add `ff_pipeline.repository.queries.injury_report_for_week(session, season_year, week)` →
  `dict[(player_id, week), InjuryReportRow]` for the BFF to consume.
- Gate test: fixture with 2–3 known injury rows; assert the query returns them correctly.

Phase 2 — dz-dashboard repo (after Phase 1 lands):
- Extend `analytics/matchups.py` box score player assembly to join the new injury report:
  add `injury_status: str | None` and `injury_body_part: str | None` to the per-player dict.
- Extend `api/schemas.py` `BoxScorePlayer` with `injury_status` and `injury_body_part`.
- Run `npm run gen:api` to regenerate the client.
- In `BoxScorePage.tsx` `PlayerRow`, show a small status badge next to the player name:
  - "Out · Knee", "Doubtful · Hamstring", "Q" for Questionable — inline after position tag.
  - Only shown when `injury_status` is not null.
  - Update the "Pts" column tooltip for `did_not_play` players to include the injury reason if
    available.

**Done when:**
- `player_injury_reports` table exists and is populated for 2009–2025.
- `/v1/matchups/{id}/box-score` returns `injury_status` + `injury_body_part` per player.
- Box score shows "Out · Knee" (or similar) for injured players; Questionable/Doubtful badges
  for players who played; plain blank for no injury report entry.
- Backend pytest + ruff + mypy green; frontend gen:api drift + typecheck + lint + test green.
- Manual click-through on matchup 73 confirms players formerly labeled bare "Out" now show the
  injury designation.

---

## Deliberately NOT in this roadmap

- **Phase 3** (NL "league historian" / insight querying; possibly predictions, trade/lineup advice)
  — separate effort; Phase 2 only *shows*. An early, low-fidelity brainstorm exists (insight-primitive
  library + tool-using agent over the BFF, "LLM narrates, analytics computes"), kept as a local
  working note for now — not committed, not a milestone. Promote it into a real PLAN if/when chosen.
- **Auth / multi-user / hosting** — localhost single-user; revisit only if you decide to host.
- **Real-time in-game scoring** — out of scope, matches Phase 1.
- **Writing to the DB or NFL.com** — never.
- **Mobile-native app** — the responsive web app covers mobile; native is out of scope.

---

## Sleeper era (D0–D8) — done 2026-11-10, released as v0.5.0

The league moved to Sleeper for 2026. Milestones are defined in `docs/sleeper/02_DASHBOARD_BUILD_PLAN.md`;
each has a plan + as-built in `docs/archive/sleeper-d{N}-*.md`.

| # | Milestone | PR |
|---|-----------|----|
| D0 | Mixed-era fixture + legacy golden snapshots | #126 |
| D1 | Provenance + capabilities | #127 |
| D2 | Source-neutral points | #129 |
| D3 | Current-season experience | #130 |
| D4 | Cross-era aggregation | #131 |
| D5 | Official brackets, divisions, potential points | #132 |
| D6 | Transaction market | #133 |
| D7 | Player status | #134 |
| D8 | Consistency pass, per-era visual baselines, release v0.5.0 | this release |

The go-live and the live 2026 re-walk followed the same day (2026-11-10).

## After the Sleeper era — review fixes + M3 (released as v0.7.0, 2026-12-10)

From `docs/reviews/2026-12-sleeper-era-review.md`: H1–H3 (#159–#161), copy pass (#162), the M3
playoff race (#164, plan `docs/archive/sleeper-m3-playoff-race.md`) and the Low-list polish (#167, on
`dev`). No roadmap milestone is open; remaining work is in `docs/ACTIVE_WORK.md` §0.
