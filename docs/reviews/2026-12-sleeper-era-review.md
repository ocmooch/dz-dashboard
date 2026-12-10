# Sleeper-era site review — 2026-12-09

Scope: the whole site on the live DB, after the 2026 Sleeper go-live (season 2026 through week 13
final, week 14 pending). Method: an API sweep of 1,771 endpoint calls (every season, team, owner,
2026 week); independent read-only recomputation against `fantasy.db`; and text and screenshot
captures of 27 SPA pages. Team references use `team_id` (public repo, no league names).

Question this answers: *does the site meet the accuracy and quality league members expect when they
review league history and the current season?*
> **Status 2026-12-10: all items addressed.** H1–H3 #159–#161; M1, M2, M4 (note), M5, M6, L1, L3, L5
> #162; M3 #164; L2, L4, L7, L8 #167; L6 with H3; L9 left as-is by decision. Open: the M4 swap to
> Sleeper's own `ppts` (your call, `docs/ACTIVE_WORK.md` §4). The housekeeping handoff below is gone.

**Mostly yes.** The data layer is sound and verified. The problems are in how a few views read
or present it. Three high-priority items are visible to every member this week.

---

## Verified clean (no action)

- **0 errors** across 1,771 endpoint calls.
- 2026 standings: W/L/PF for all 12 teams equal a recount from `matchups`. Bracket seeds match
  standings order.
- 2026 box scores: the starter-point sum equals `team_score` for all 156 finalized team-weeks.
  Reconstructed points equal Sleeper's on all but 2 of 1,404 starter rows.
- No team-week has more than 17 roster rows. Bench churn is fixed upstream (danger-zone PR #96).
- The pending week 14 is excluded from standings, records, Home and box scores ("awaiting final").
- FAAB spend equals Sleeper's `waiver_budget_used` (spot check `team_id` 202: $95). The transaction
  count reconciles too.
- All-play expected wins, recomputed independently, match the API.
- A manager's career W-L equals the sum of their season rows plus 2026 to date (spot check).

---

## High: fix first

### H1. The timeline reports the Sleeper move as 6 false "major scoring rule changes" and drops the real new rules
- **Where:** `/timeline` (and `/seasons`), season 2026. `analytics/league_history.py`
  `_rule_signature` (~L203) and `_scoring_rule_changes` (~L222–270).
- **What:** the signature includes `raw_text`. Sleeper rules carry `sleeper:<key>` text, so rules
  with identical values show as changed: "Touchdowns: 6 points → sleeper:def_td" and
  "Points Allowed 0: 10 points → sleeper:pts_allow_0", all tagged MAJOR. The list is then cut at 8
  (`changes[:8]`), so only 2 of the 7 real new rules appear. The additions show raw keys
  ("defense: blocked_kicks"). The page header promises "nothing is dropped".
- **Evidence:** 2025 has 51 rules, 2026 has 58. Every 2025 key has identical values in 2026. The
  only real changes are 7 additions (40+ yd plays, blocked kicks, defensive 2-pt, ST fumble
  recoveries, fumble-return TD).
- **Fix:** compare the numeric signature only (points, unit, thresholds, flat points). Label rules
  from the prior season's `raw_text` or a humanized key. Show every change: collapse past N
  instead of truncating. Add a test with a renamed-key rule set.

### H2. Player pages show the unfinished week as a 0-point "Did not play" for every 2026 player
- **Where:** `/players/:id`, the weekly chart and footnote. `analytics/players.py`
  `player_scoring` (~L120–160).
- **What:** the roster read takes Sleeper's live `platform_points = 0` for the pending week. The
  week becomes `points: 0.0, zero_reason: did_not_play`, so the footnote reads "wk14 † Did not
  play (inactive / injury)" (example: Jahmyr Gibbs). This breaks two hard rules: never render 0
  for missing data, and the unfinished week is unscored.
- **Fix:** skip the pending week via `game_state`/`platform.week_state()`, like the box score and
  team views. Add a mixed-era fixture test.

### H3. Matchups opens on week 1, not the current week
- **Where:** `/matchups` from the nav. `web/src/features/matchups/MatchupsPage.tsx` ~L127
  (`params.get("week") ?? "1"`).
- **What:** in season, a member opening Matchups lands on September's games. Only Home's "All
  matchups →" passes `?week=`.
- **Fix:** with no `?week`, default to the pending week (else the last finalized week) for the
  in-progress season, and to the final week for a completed season. Use values the BFF already
  returns (`/v1/seasons/current`, season summary), so no client-side math.

---

## Medium

### M1. Home "Top scorers" card is single-week bests, labelled like season leaders
The card shows 57.30, 56.20, … (best single weeks). The real 2026 season leader has 367.90 (Stats ›
Season totals). Rename it "Best single weeks", or show season totals.

### M2. The "Monster game" flag mislabels its rank
`analytics/matchup_flags.py` ~L304 flags the top 3 starter weeks but writes "— top performance of
the season" on every one. Example: week 13, Justin Jefferson's 48.9 is the #3 starter week; 57.3
and 56.2 rank above it. Use the rank ("#3 starter week of 2026"), or say "top-3" in the copy.

### M3. No playoff-race picture with one regular-season week left
Week 14 is the last regular-season week, and the playoffs start in week 15. Standings has no
playoff line and no clinched or eliminated markers. The Playoffs bracket shows no seed numbers.
This is the single most-wanted in-season view. Add BFF-computed `clinched` / `eliminated` /
`seed` fields to standings, render them, and show seed numbers on the bracket.

### M4. Potential points disagree with Sleeper's official figure, and the note claims the opposite direction
For 6 of 12 teams the standings Potential column is **below** Sleeper's `ppts` (by 0.5–9.5; e.g.
`team_id` 196: 1,631.96 vs 1,641.46). The footnote says it "can run above Sleeper's figure".
The likely cause is that Sleeper counts players who were on the roster mid-week (the rows removed
by the churn fix). The 2026 capability says official potential points are `available`. Use
Sleeper's `ppts` for the 2026 season total, or fix the note.

### M5. The draft board hides real team names
`web/src/features/draft/DraftPage.tsx` ~L209 drops the team name whenever it contains the owner's
display name (meant to catch the `"<owner>'s Team"` fallback). One manager's real team names
match that substring, so they never show on the board in any season. Match only the fallback
pattern.

### M6. Stale copy on high-traffic pages
- Home "Last completed season" card: "Playoff bracket structure is not inferred until the bracket
  endpoint is proven." This has been stale since D5 (already noted in ACTIVE_WORK, still live).
  The fix changes the legacy Home visual baseline.
- About › Known gaps: "Standings, lineups & matchups — reconstructed" and "Player identity —
  NFL.com roster…" are wrong for 2026, which is official Sleeper data.

---

## Low / polish

- **L1. Counts shown as decimals.** Stories: "LOSSES BY 5 OR FEWER 18.00" and "REPEATED NAMES 4.00".
  Manager story: "9.00 actual vs 7.00 expected", "cost them 3.00 wins". Standings luck shows
  "-0.00".
- **L2. Rivalries "Currently riding" streaks against long-gone managers** (a W5 against a manager
  who left in 2013). Limit it to active opponents.
- **L3. Copy that assumes the season is over:** the standings rank chart legend "gold = champion ·
  red = Sacko", and Playoffs "Power at playoff entry / who entered the bracket strongest", both
  shown before the regular season ends.
- **L4. Box-score details:** IR/RES players get a projection and a negative "value" (they can't
  score). Injury "Out" shows on bye-week players. DST short names read "D. Broncos" /
  "M. Vikings". The draft impact chart labels a suffixed name as "Jr.".
- **L5. Lost bids:** a team's own superseded bid shows as "won by" the same team. Sleeper's raw
  failure text ("Unfortunately, your roster will have too many players…") is shown verbatim.
- **L6. Matchups weeks 15–17** say "No games this week", although the official bracket pairings
  exist. Link to Playoffs, or show the pairings as "awaiting final".
- **L7. `/v1/league/overview`** returns `platform: nfl_com`, `current_year: 2025`, from the stale
  upstream `leagues` row. Not rendered today. Fix upstream or derive it from seasons.
- **L8. Performance:** owner endpoints take 15–60 s under concurrent load (the Managers page timed
  out at 180 s during the sweep) and ~2 s alone. Fine for local use; worth caching if shared.
- **L9. Manager display-name casing is mixed:** six legacy nicknames are lowercase. This is data,
  upstream `owners.display_name`. User decision.

---

## Housekeeping

- `docs/handoffs/sleeper-roster-projection-fidelity.md` (untracked) was implemented upstream
  (danger-zone PR #96, plus #99/#106). Archive or delete it.

## Suggested order

H1 → H2 → H3 (one small branch each, or one "sleeper-era accuracy" pass) → M3 (a feature; plan
first) → M1/M2/M5/M6 (copy and label pass) → M4 → Low items as one polish pass.
