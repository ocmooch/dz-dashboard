# PROGRESS.md — dz-dashboard (Phase 2)

The single source of truth for "where we are." **Read this first every session** instead of
re-scanning `analytics/` and `web/`. Keep it short and current — update it at every checkpoint
and at the end of every milestone. This file is what makes the plan/build/verify split cheap.

How to use it (see `CLAUDE.md` + `.claude/skills/milestone-session`):
- At session start, read this, then `docs/ACTIVE_WORK.md` §0 for the open list. For a milestone,
  read its one row (`docs/09_ROADMAP.md` P#, or `docs/sleeper/02` D#) and its plan in `docs/plans/`
  if one exists (merged plans move to `docs/archive/`). Stop there — don't browse the tree.
- At session end / checkpoint, update **Current state**, **Next**, and **Open items**.
- Aggregated history lives in `docs/archive/COMPLETED_WORK.md` (done) and `CHANGELOG.md`
  (reverse-chron passes); all remaining/open scope lives in `docs/ACTIVE_WORK.md`.

---

## Current state

*(Reconciled 2026-12-10. Per-pass history moved out: `CHANGELOG.md` has every pass/PR, and
`docs/archive/COMPLETED_WORK.md` has the organised record. Older long-form entries are in git history.)*

- **`dev` = everything merged, through PR #168.** In flight: plan PR #169 and
  `feature/followups-2026-12` (Track 1 of the follow-ups plan, built and stacked on #169).
- **Released:** `main` at **v0.7.0** (2026-12-10). Merged to `dev` after it: #167 only.
- **Live DB:** carries the 2026 Sleeper season (go-live 2026-11-10, Wednesday capture auto-loads
  each finished week). The unfinished week is unscored (`docs/sleeper/00_UPSTREAM_STATE.md` §3).
- **Done programs:** Phase 2 P0–P12 + all review fix-passes; Sleeper era D0–D8 (v0.5.0); the Sleeper-era
  review fixes (#158–#162) and the review's Low list (#167); M3 playoff race (#164); Resonance builds
  #1–#7 + Viz/Insights Lab (#120); bonus-scoring fidelity (#99).
- **Sleeper-era sessions:** start with `docs/sleeper/00_UPSTREAM_STATE.md`.
- **Last full gate (#167):** pytest 689, ruff, mypy, no contract drift, format, tsc, vitest 272. e2e
  was not run then; two e2e failures were already known (see memory `ci-merge-gating-and-e2e-debt`).

## Next

**No milestone in flight (reconciled 2026-12-10).** Everything up to and including the review polish
is merged to `dev`: Sleeper era D0–D8 (v0.5.0) and the 2026 go-live (2026-11-10), the Sleeper-era review
fixes (#158–#162), M3 playoff race (#164, released v0.7.0) and the review polish (#167, which closed the
review's Low list). The Resonance Leg builds #1–#7 + Viz/Insights Lab (#120) and bonus-scoring fidelity
are merged too.

**Build plan for the open list: `docs/plans/followups-2026-12.md`** (decisions A1–A13; Track 1 =
dashboard follow-ups pass, Track 2 = upstream F-25, Track 3 = config-ledger PLAN).

**Track 1 is built** on `feature/followups-2026-12` (A2, A3, A5–A8, cleanup, A4 + badge checks).
Next: the click-through on the real DB, e2e, then the PR to `dev`.

**The open list is `docs/ACTIVE_WORK.md` §0** (re-verified against code + live DB 2026-12-10). In short:
1. **Small dashboard follow-ups** (§5): built in Track 1 (above); only M3-Q1 stays open, pending a
   finished week 14.
2. **Upstream (`../danger-zone`)** (§2): F-25 player-metadata residuals; M3 asks (seeding history,
   future-week pairings); FFC 2025 ADP (source-dependent).
3. **League-history expansion** (§3): gated only on the per-season config ledger.
4. **Resonance Leg** (`docs/PHASE2_5_RESONANCE.md`, lower priority): further signature metrics / viz
   from the charter; Lab exhibits still waiting for a permanent home.
5. **Phase 3** — NL "league historian" brainstorm; a local note, not a milestone. A PLAN session
   promotes it if chosen.

## Open items / deviations

Open work lives in `docs/ACTIVE_WORK.md` §0 (reconciled 2026-12-10). Standing conventions only:

- **League relevance = ever-rostered only** (not "ever scored"): the pipeline scores the whole NFL,
  so "scored" is not a league-relevance signal.
- **`made_playoffs = None`** where a season's bracket can't be split honestly — intentional (F-49 ☑).
- Formerly listed here, now ☑: historical divisions (#82), phantom week-1 teams and 2010 transactions
  with no `effective_week` (both fixed upstream). The 39 2010 `DATA` roster-drift badges these caused
  are gone (0 on the live DB, re-checked 2026-12-10).

---

## Milestone tracker

### Phase 2 (P0–P12, from `docs/09_ROADMAP.md`)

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

### Sleeper era (D0–D8, from `docs/sleeper/02_DASHBOARD_BUILD_PLAN.md`)

| # | Milestone | Status | PR / notes |
|---|-----------|--------|------------|
| D0 | Mixed-era fixture + legacy golden snapshots | ☑ | #126 |
| D1 | Provenance + capabilities | ☑ | #127 |
| D2 | Source-neutral points | ☑ | #129 |
| D3 | Current-season experience | ☑ | #130 |
| D4 | Cross-era aggregation | ☑ | #131 |
| D5 | Official brackets, divisions, potential points | ☑ | #132 |
| D6 | Transaction market | ☑ | #133 |
| D7 | Player status | ☑ | #134 |
| D8 | Consistency pass, per-era baselines, release | ☑ | #135, v0.5.0 |
| — | 2026 go-live (upstream) + live re-walk | ☑ | 2026-11-10; Home champion fix #138 (v0.5.1) |

### After the Sleeper era (review `docs/reviews/2026-12-sleeper-era-review.md`)

| Item | Status | PR / notes |
|------|--------|------------|
| H1–H3 timeline rule diff, player pending week, matchups default week | ☑ | #159–#161 |
| M1, M2, M4 (note), M5, M6 + L1, L3, L5 copy pass | ☑ | #162 |
| M3 playoff race | ☑ | #164 (plan #163), v0.7.0 |
| L2, L4, L7, L8 (L9 left by decision) | ☑ | #167 |
| M4 swap to Sleeper's own `ppts` figure | ☑ | decided: no swap (plan A1) |

### Releases

`main` tags: v0.5.0 (D0–D8) · v0.5.1 (#138) · v0.6.0 (#144, #148) · v0.6.1 (#151, #152) · v0.6.2 (#155)
· **v0.7.0** (#158–#164, latest). Merged to `dev` after v0.7.0: #167.

Status key: ☐ todo · ◐ in progress · ⊘ needs a decision · ☑ done.
