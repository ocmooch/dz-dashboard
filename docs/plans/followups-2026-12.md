# Plan — December 2026 follow-ups pass (+ the next two tracks)

PLAN session 2026-12-10. Source: `docs/ACTIVE_WORK.md` §0/§2/§4/§5, re-checked against code and the
live DB (read-only). The user handed the open decisions to the agent ("not mission-critical"); the
decisions below are the agent's, all reversible. The ones kept for the user are listed at the end.

## Decisions taken (agent, 2026-12-10)

| # | Question | Decision | Why |
|---|----------|----------|-----|
| A1 | **M4**: show Sleeper's `ppts` as the Sleeper-era potential points? | **No swap.** The computed figure stays the headline in every era; Sleeper's `ppts` stays the tooltip cross-check. Close M4. | Efficiency and the all-time potential and luck rankings compare eras, so every era needs the same method. `ppts` is a whole-season snapshot that includes players who were rostered only mid-week, and it can't be split by week (it would break the unfinished-week rule). The note is already direction-neutral (#162). |
| A2 | Legacy-bracket seeds: what field size? | **Read it from the bracket**: field = the distinct teams in playoff- or championship-tier games (`bracket.postseason_classification`), byes = teams that enter after round 1. On the live DB this is 6 teams with 2 byes in every season 2010–2025. Show seeds **only when they fit** the observed bracket (the byes are the top seeds and the round-1 pairings match). Otherwise show no seeds. Never take a field size from config. | The data supports it. The M3 "seeds only when they fit" rule already guards against a wrong tiebreak. |
| A3 | Bye-list order | By seed when there are seeds, else by season-correct team name. | Cosmetic. Team id is meaningless to readers. |
| A4 | M3-Q1 (Sleeper's tiebreak for 3+-team ties) | **Nothing to build.** Run a one-off read-only check of the captured 2026 bracket seeding for 3+-way record ties. If one exists, compare it with wins→PF and record the result in ACTIVE_WORK. If none, leave the item open until a tie appears. The engine stays wins→PF. | It can only be settled from data. |
| A5 | FAAB market "% of budget" | Per-team denominator = `season_budget(season)` + that team's total mid-season credits (reuse `teams._budget_credits_for_team`; move it to a shared helper if importing it would create a cycle). | Matches the per-team budget card. |
| A6 | `aggregation.is_move` has no consumer | **Delete it** (and its test) unless A5 needs it. | Dead code. |
| A7 | `*` bench-or-reserve hint | Sleeper seasons only: name the players whom that week's Sleeper status snapshot lists as IR. Legacy seasons keep the hint as it is. Gap: no snapshot for the week → the hint as it is now, never a guess. | Small honesty gain. |
| A8 | 2010–2019 division tables: Potential points | Add the Potential column using the same `PotentialCell` / `potential_points` the main table uses. If the division rows lack the field, add it in the BFF schema (no math in `web/`) and run `gen:api`. | Matches the 2020+ tables. |
| A9 | F-25 ghost players (400 never-rostered, never-scored) | **Keep them in the DB and delete nothing.** The dashboard already filters by ever-rostered, so record that as the policy. | Deleting from Phase 1 is out of scope and not needed. |
| A10 | F-25 `is_active` meaning | Means "on an NFL roster in the latest captured season". Historical views never read it. Write that in the upstream docs; no dashboard change. | Stops it from drifting again. |
| A11 | F-25 `last_season` / `rookie_year` nulls | Backfill upstream from rows the DB already has (`player_season_positions` / scored stats: max and min season). Then add `last_season` to `PlayerOut` in the dashboard. | Additive and data-driven. |
| A12 | M3 upstream asks (seeding history, future pairings) | **Defer to the 2027 offseason.** | The 2026 regular season is over (weeks 1–14), so a race engine has nothing left to use them on this year. |
| A13 | League-history expansion / config ledger (§3) | The next milestone after this pass, with its **own PLAN session**. Switch years come from `setting_change` data, with a `DataGap` where the data is silent. Nobody is asked to supply them. | Its only gate is the ledger, and the ledger can be built from data. |

## Track 1 — dashboard follow-ups pass (one branch, one PR, like #167)

Branch `feature/followups-2026-12` from `dev`. Work items (each a separate commit):

1. **A5 + A6** — `analytics/faab_market.py` (the `pct_of_budget` call at ~L200); `aggregation.py`
   `is_move`. Test: `tests/dashboard/test_faab_market.py`: a team with a +credit gets the larger
   denominator (fixture or a synthetic `setting_change`).
2. **A2 + A3** — `analytics/bracket.py` (`_build_bracket_section` `sorted(bye_tids)` ~L138;
   seeds), `analytics/platform.py::playoff_field_size` (add a derived legacy path next to the
   Sleeper one, or a sibling `derived_playoff_field`). Keep `None` when the classification can't
   split the bracket (`consolation_distinguished` False → e.g. 2010 is still derivable, so check it).
   Tests: `test_bracket.py` / `test_playoff_race.py`: legacy fixture season gets field 6 / 2
   byes / seeds when they fit, and no seeds when they don't. Note: the fixture's decided bracket is
   seeded by points, so it shows no seeds by design (ACTIVE_WORK §5). Use or extend a fixture season
   where wins→PF fits. Expect legacy standings/bracket visual baselines to change: update them
   deliberately.
3. **A7** — `web/src/features/matchups/BoxScorePage.tsx` ~L439 + the BFF box-score schema (the
   IR names come from the BFF via `analytics/player_status.py`; no logic in web). `gen:api`.
4. **A8** — `web/src/features/standings/StandingsPage.tsx` `DivisionTable` (~L130) + the
   division-row schema if needed.
5. **Cleanup** — the `owners.py` docstring still calls `is_consolation` "unpopulated" (ACTIVE_WORK §2
   F-49).
6. **A4 check** + **re-check the 39 2010 `DATA` badges** (ACTIVE_WORK §5): read-only scripts in the
   scratchpad, with results written into ACTIVE_WORK. No code change unless badges remain.

Done when: the full green gate passes (including e2e if baselines changed; the 2 known e2e failures
stay as they are); the bracket (a legacy season + 2026), Standings divisions 2010–2019, a 2026 box
score and the FAAB market have been clicked through on the real DB; ACTIVE_WORK §0/§4/§5 and PROGRESS
are updated; the PR goes to `dev`.

## Track 2 — upstream F-25 (`../danger-zone`, separate branch/PR)

A9–A11: backfill `last_season` / `rookie_year`, document `is_active` and the ghost-player policy, and
rerun the audit counts in `docs/handoffs/players-audit-danger-zone.md`. The live DB is written only
by danger-zone's own reviewed load path, never by this repo. Then the dashboard adds `PlayerOut.last_season`
(+ `gen:api`), in Track 1 if it is still open, else as its own small PR.

**Outcome (2026-12-10):** already done upstream before this track started. `last_season` was populated
wherever nflverse matches, and the semantics and ghost policy were documented in danger-zone
`docs/04_DATA_MODEL.md`. The dashboard already renders `last_season`. The residual nulls have no rows to
backfill from, so A11's backfill was dropped (backfilling DEF rows would invent a career). Upstream defines
`is_active` as the raw nflverse status snapshot, which supersedes A10's wording. The only change was
re-audit counts (danger-zone PR #112). F-25 is closed.

## Track 3 — config ledger / league-history expansion (A13)

PLAN session only after Tracks 1–2: write `docs/plans/league-config-ledger.md` from ACTIVE_WORK §3
and `docs/archive/seasons-league-changes-inventory.md`.

## Kept for the user (not delegated)

- `docs/ACTIVE_WORK.md` §7 end-of-Phase-2 retrospective questions (which views you used, and so on).
- Direction choices: which Resonance signature metric to build next, whether Lab exhibits get a
  permanent home, and whether Phase 3 (NL historian) is promoted to a milestone.
- Any release (`dev → main` + tag) after Track 1 merges.
