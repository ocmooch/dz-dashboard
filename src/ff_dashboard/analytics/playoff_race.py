"""Playoff race: seeds, clinch/elimination status and "what needs to break your way".

Pure ``rows → metrics`` (no Session). Plan: ``docs/archive/sleeper-m3-playoff-race.md`` §2.

Seeding rule (Sleeper default, ``playoff_seed_type = 0``; verified against the captured
bracket and the app's Playoff Scenarios view): win percentage (ties count half), then
season points for. Byes: ``2^ceil(log2 field) - field``.

Badges are **strictly sound**: a status is claimed only if it holds in every outcome of
the remaining games, ties included. A win-pct tie goes to points for, which is unknown
while either team still plays, so it counts against the team when testing a clinch and
for it when testing an elimination.

Scenarios leave out tied games (decimal scoring makes them practically impossible) and
carry a plausibility from the season's own weekly score distribution.
"""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal

Outcome = Literal["a", "b", "tie"]

# Paths less likely than this are grouped as long shots by the SPA (collapsed, never dropped).
LONG_SHOT_THRESHOLD = 0.001
# Monte Carlo samples for path plausibility (seeded, so payloads are stable).
PLAUSIBILITY_SAMPLES = 20_000
PLAUSIBILITY_SEED = 20261210


@dataclass(frozen=True)
class RaceTeam:
    team_id: int
    wins: int
    losses: int
    ties: int
    points_for: float
    games_left: int  # remaining regular-season games, the pending week included


def bye_count(field_size: int) -> int:
    """First-round byes in a single-elimination field: fill up to the next power of two."""
    if field_size <= 1:
        return 0
    return int(2 ** math.ceil(math.log2(field_size))) - field_size


def _pct(wins: int, ties: int, games: int) -> Fraction:
    return Fraction(2 * wins + ties, 2 * games) if games else Fraction(0)


def _order(teams: list[RaceTeam]) -> list[RaceTeam]:
    """Current order: win pct (ties half), then points for."""
    return sorted(
        teams,
        key=lambda t: (-_pct(t.wins, t.ties, t.wins + t.losses + t.ties), -t.points_for),
    )


def current_seeds(teams: list[RaceTeam], field_size: int) -> dict[int, int | None]:
    """team_id → seed by the current order if inside the field, else ``None``."""
    return {
        t.team_id: (i if i <= field_size else None) for i, t in enumerate(_order(teams), start=1)
    }


def _remaining_valid(teams: list[RaceTeam], remaining: list[tuple[int, int]] | None) -> bool:
    if remaining is None:
        return False
    ids = {t.team_id for t in teams}
    left = {t.team_id: 0 for t in teams}
    for a, b in remaining:
        if a not in ids or b not in ids or a == b:
            return False
        left[a] += 1
        left[b] += 1
    return all(left[t.team_id] == t.games_left for t in teams)


def _seed_bounds(
    me: RaceTeam,
    my_pct: Fraction,
    others: list[tuple[RaceTeam, Fraction]],
) -> tuple[int, int]:
    """(best, worst) seed for ``me`` given every team's final pct.

    A pct tie is decided by points for: known only when both teams have no games left.
    """
    ahead = 0
    unknown = 0
    for t, p in others:
        if p > my_pct:
            ahead += 1
        elif p == my_pct:
            if me.games_left == 0 and t.games_left == 0 and t.points_for != me.points_for:
                ahead += t.points_for > me.points_for
            else:
                unknown += 1
    return 1 + ahead, 1 + ahead + unknown


def _status(best_worst: list[tuple[int, int]], field: int, byes: int) -> str:
    worst = max(w for _, w in best_worst)
    best = min(b for b, _ in best_worst)
    if byes and worst <= byes:
        return "clinched_bye"
    if worst <= field:
        return "clinched"
    if best > field:
        return "eliminated"
    return "alive"


def playoff_race(
    teams: list[RaceTeam],
    remaining: list[tuple[int, int]] | None,
    field_size: int | None,
    *,
    exact_limit: int = 10,
) -> dict[str, Any] | None:
    """``{"method", "bye_count", "teams": {team_id: {seed, seed_range, playoff_status}}}``.

    ``None`` when ``field_size`` is falsy or not smaller than the league (a gap, never a guess).
    """
    if not field_size or field_size >= len(teams):
        return None
    byes = bye_count(field_size)
    seeds = current_seeds(teams, field_size)
    total = {t.team_id: t.wins + t.losses + t.ties + t.games_left for t in teams}
    out: dict[int, dict[str, Any]] = {}

    if all(t.games_left == 0 for t in teams):
        for t in teams:
            s = seeds[t.team_id]
            status = (
                "clinched_bye"
                if s is not None and s <= byes
                else "clinched"
                if s is not None
                else "eliminated"
            )
            out[t.team_id] = {"seed": s, "seed_range": None, "playoff_status": status}
        return {"method": "final", "bye_count": byes, "teams": out}

    if _remaining_valid(teams, remaining) and len(remaining or []) <= exact_limit:
        assert remaining is not None
        per: dict[int, list[tuple[int, int]]] = {t.team_id: [] for t in teams}
        for combo in itertools.product(("a", "b", "tie"), repeat=len(remaining)):
            pct = _final_pcts(teams, remaining, combo, total)
            for t in teams:
                others = [(o, pct[o.team_id]) for o in teams if o.team_id != t.team_id]
                per[t.team_id].append(_seed_bounds(t, pct[t.team_id], others))
        for t in teams:
            bw = per[t.team_id]
            best = min(b for b, _ in bw)
            worst = max(w for _, w in bw)
            out[t.team_id] = {
                "seed": seeds[t.team_id],
                "seed_range": [min(best, field_size + 1), min(worst, field_size + 1)],
                "playoff_status": _status(bw, field_size, byes),
            }
        return {"method": "exact", "bye_count": byes, "teams": out}

    # Bounds: each team independently between losing and winning every remaining game.
    lo = {t.team_id: _pct(t.wins, t.ties, total[t.team_id]) for t in teams}
    hi = {t.team_id: _pct(t.wins + t.games_left, t.ties, total[t.team_id]) for t in teams}
    for t in teams:
        others_hi = [(o, hi[o.team_id]) for o in teams if o.team_id != t.team_id]
        others_lo = [(o, lo[o.team_id]) for o in teams if o.team_id != t.team_id]
        _, worst = _seed_bounds(t, lo[t.team_id], others_hi)
        best, _ = _seed_bounds(t, hi[t.team_id], others_lo)
        out[t.team_id] = {
            "seed": seeds[t.team_id],
            # Sound but wide: every team independently at its extremes.
            "seed_range": [min(best, field_size + 1), min(worst, field_size + 1)],
            "playoff_status": _status([(best, worst)], field_size, byes),
        }
    return {"method": "bounds", "bye_count": byes, "teams": out}


def _final_pcts(
    teams: list[RaceTeam],
    remaining: list[tuple[int, int]],
    combo: tuple[str, ...],
    total: dict[int, int],
) -> dict[int, Fraction]:
    w = {t.team_id: t.wins for t in teams}
    ti = {t.team_id: t.ties for t in teams}
    for (a, b), o in zip(remaining, combo, strict=True):
        if o == "a":
            w[a] += 1
        elif o == "b":
            w[b] += 1
        else:
            ti[a] += 1
            ti[b] += 1
    return {tid: _pct(w[tid], ti[tid], total[tid]) for tid in w}


# The scenarios panel opens with this many regular-season weeks left (pending week included),
# or at the first clinch/elimination (user-confirmed clarity gate, plan §4.1).
OPEN_PHASE_WEEKS_LEFT = 2


def race_phase(method: str, statuses: list[str], weeks_left: int) -> str:
    """Clarity gate: ``final`` | ``open`` | ``early`` (plan §4.1; no hardcoded week)."""
    if method == "final":
        return "final"
    if any(s != "alive" for s in statuses) or weeks_left <= OPEN_PHASE_WEEKS_LEFT:
        return "open"
    return "early"


# --- Scenarios -----------------------------------------------------------------------------

# A term is a frozenset of literals:
#   ("g", game_index, winner_team_id)  — that game's result
#   ("pf", other_team_id)              — self finishes ahead of other on season points for
Literal_ = tuple[Any, ...]
Term = frozenset[Literal_]


def _absorb(terms: set[Term]) -> set[Term]:
    return {t for t in terms if not any(o < t for o in terms)}


def _prime_implicants(terms: set[Term]) -> set[Term]:
    """Blake canonical form by iterated consensus on game variables (PF atoms are positive)."""
    terms = _absorb(terms)
    changed = True
    while changed:
        changed = False
        tl = list(terms)
        new: set[Term] = set()
        for x, y in itertools.combinations(tl, 2):
            gx = {(lit[1], lit[2]) for lit in x if lit[0] == "g"}
            gy = {(lit[1], lit[2]) for lit in y if lit[0] == "g"}
            opposed = [g for g, win in gx if any(g == h and win != v for h, v in gy)]
            if len(opposed) != 1:
                continue
            g = opposed[0]
            c = frozenset(lit for lit in x | y if not (lit[0] == "g" and lit[1] == g))
            if not any(o <= c for o in terms) and not any(o <= c for o in new):
                new.add(c)
        if new:
            terms = _absorb(terms | new)
            changed = True
    return terms


def _goal_terms(
    me: RaceTeam,
    teams: list[RaceTeam],
    remaining: list[tuple[int, int]],
    k: int,
) -> set[Term]:
    """Terms under which ``me`` finishes seed ≤ k (no tied games)."""
    total = {t.team_id: t.wins + t.losses + t.ties + t.games_left for t in teams}
    terms: set[Term] = set()
    one_week = all(t.games_left <= 1 for t in teams)
    for combo in itertools.product(("a", "b"), repeat=len(remaining)):
        pct = _final_pcts(teams, remaining, combo, total)
        mine = pct[me.team_id]
        ahead = 0
        tied: list[RaceTeam] = []
        for t in teams:
            if t.team_id == me.team_id:
                continue
            if pct[t.team_id] > mine:
                ahead += 1
            elif pct[t.team_id] == mine:
                if me.games_left == 0 and t.games_left == 0:
                    ahead += t.points_for > me.points_for
                else:
                    tied.append(t)
        need = len(tied) - (k - 1 - ahead)  # how many tied teams I must finish ahead of
        games = frozenset(
            ("g", i, a if o == "a" else b)
            for i, ((a, b), o) in enumerate(zip(remaining, combo, strict=True))
        )
        if need <= 0:
            terms.add(games)
            continue
        if need > len(tied):
            continue
        winner_vs = {}  # opponent → did I win, for the head-to-head implication
        if one_week:
            for (a, b), o in zip(remaining, combo, strict=True):
                if me.team_id in (a, b):
                    other = b if a == me.team_id else a
                    winner_vs[other] = (o == "a") == (a == me.team_id)
        for subset in itertools.combinations(tied, need):
            atoms: set[Literal_] = set()
            feasible = True
            for t in subset:
                margin = t.points_for - me.points_for  # I must outscore t by more than this
                if t.team_id in winner_vs:
                    if winner_vs[t.team_id] and margin < 0:
                        continue  # beat them and already ahead: implied
                    if not winner_vs[t.team_id] and margin >= 0:
                        feasible = False  # lost to them, yet must outscore them
                        break
                atoms.add(("pf", t.team_id))
            if feasible:
                terms.add(games | frozenset(atoms))
    return terms


def _feasible(
    term: Term, me: RaceTeam, teams: dict[int, RaceTeam], remaining: list[tuple[int, int]]
) -> bool:
    if not all(t.games_left <= 1 for t in teams.values()):
        return True
    winners = {lit[1]: lit[2] for lit in term if lit[0] == "g"}
    for lit in term:
        if lit[0] != "pf":
            continue
        other = teams[lit[1]]
        for i, (a, b) in enumerate(remaining):
            if (
                {a, b} == {me.team_id, other.team_id}
                and i in winners
                and winners[i] == other.team_id
                and other.points_for >= me.points_for
            ):
                return False
    return True


def _drop_implied(term: Term, teams: dict[int, RaceTeam], remaining: list[tuple[int, int]]) -> Term:
    """Drop a PF atom another atom implies through a game result (single week only).

    "Stay ahead of Z" with Z beating Y means I'm ahead of Y too, when Y needs no bigger edge:
    ``s_me - s_Y > s_me - s_Z > pf_Z - pf_me >= pf_Y - pf_me``.
    """
    if not all(t.games_left <= 1 for t in teams.values()):
        return term
    beat = {}  # loser → winner of that game
    for lit in term:
        if lit[0] == "g":
            a, b = remaining[lit[1]]
            beat[b if lit[2] == a else a] = lit[2]
    atoms = {lit[1] for lit in term if lit[0] == "pf"}
    drop = {
        y
        for y in atoms
        if beat.get(y) in atoms and teams[beat[y]].points_for >= teams[y].points_for
    }
    return frozenset(lit for lit in term if not (lit[0] == "pf" and lit[1] in drop))


def _render_term(
    term: Term, me: RaceTeam, teams: dict[int, RaceTeam], remaining: list[tuple[int, int]]
) -> list[dict[str, Any]]:
    conds: list[dict[str, Any]] = []
    for lit in sorted(term, key=lambda x: (x[0] != "g", x[1])):
        if lit[0] == "g":
            a, b = remaining[lit[1]]
            if me.team_id in (a, b):
                conds.append(
                    {
                        "kind": "result",
                        "team_id": me.team_id,
                        "result": "win" if lit[2] == me.team_id else "loss",
                    }
                )
            else:
                loser = b if lit[2] == a else a
                # Sleeper phrases other games by the rival that must lose; name the loser
                # when it is a rival of mine, else the winner.
                conds.append({"kind": "result", "team_id": loser, "result": "loss"})
        else:
            other = teams[lit[1]]
            gap = round(other.points_for - me.points_for, 2)
            if gap < 0:
                conds.append(
                    {
                        "kind": "stay_ahead",
                        "team_id": me.team_id,
                        "other_id": other.team_id,
                        "lead": -gap,
                    }
                )
            else:
                conds.append(
                    {
                        "kind": "outscore",
                        "team_id": me.team_id,
                        "other_id": other.team_id,
                        "by": round(gap + 0.01, 2),
                    }
                )
    return conds


def term_holds(
    term: Term,
    me_id: int,
    teams: dict[int, RaceTeam],
    remaining: list[tuple[int, int]],
    scores: dict[int, float],
) -> bool:
    """Whether a term holds for one week of ``scores`` (single remaining week)."""
    for lit in term:
        if lit[0] == "g":
            a, b = remaining[lit[1]]
            win = a if scores[a] > scores[b] else b
            if win != lit[2]:
                return False
        else:
            o = lit[1]
            if teams[me_id].points_for + scores[me_id] <= teams[o].points_for + scores[o]:
                return False
    return True


def _plausibility(
    terms: list[Term],
    me_id: int,
    teams: dict[int, RaceTeam],
    remaining: list[tuple[int, int]],
    score_dist: tuple[float, float],
) -> list[float]:
    rng = random.Random(PLAUSIBILITY_SEED)
    mu, sd = score_dist
    hits = [0] * len(terms)
    ids = list(teams)
    for _ in range(PLAUSIBILITY_SAMPLES):
        scores = {t: rng.gauss(mu, sd) for t in ids}
        for i, term in enumerate(terms):
            if term_holds(term, me_id, teams, remaining, scores):
                hits[i] += 1
    return [round(h / PLAUSIBILITY_SAMPLES, 4) for h in hits]


def playoff_scenarios(
    teams: list[RaceTeam],
    remaining: list[tuple[int, int]] | None,
    field_size: int | None,
    *,
    score_dist: tuple[float, float] | None = None,
    exact_limit: int = 10,
) -> list[dict[str, Any]] | None:
    """One entry per (team, undecided goal): ``{team_id, goal, shared, paths}``.

    ``goal`` is ``"bye"`` or ``"berth"``. ``paths`` is an OR of minimal sufficient condition
    sets (prime implicants), fewest conditions first; each path is ``{conditions,
    plausibility, long_shot}``. ``shared`` holds the conditions common to every path (the
    paths then list only the rest). ``None`` unless the exact method applies.
    """
    race = playoff_race(teams, remaining, field_size, exact_limit=exact_limit)
    if race is None or race["method"] != "exact" or remaining is None:
        return None
    assert field_size is not None
    by_id = {t.team_id: t for t in teams}
    single_week = all(t.games_left <= 1 for t in teams)
    entries: list[dict[str, Any]] = []
    for t in _order(teams):
        status = race["teams"][t.team_id]["playoff_status"]
        goals: list[tuple[str, int]] = []
        if status == "alive":
            goals.append(("berth", field_size))
        if race["bye_count"] and status in ("alive", "clinched"):
            goals.append(("bye", race["bye_count"]))
        for goal, k in goals:
            raw = _goal_terms(t, teams, remaining, k)
            if not raw:
                continue  # only a tied game could get there
            primes = list(
                _absorb(
                    {
                        _drop_implied(p, by_id, remaining)
                        for p in _prime_implicants(raw)
                        if _feasible(p, t, by_id, remaining)
                    }
                )
            )
            if not primes or frozenset() in primes:
                continue  # decided once tied games are set aside
            plaus: list[float | None]
            if score_dist and single_week:
                plaus = list(_plausibility(primes, t.team_id, by_id, remaining, score_dist))
            else:
                plaus = [None] * len(primes)
            ranked = sorted(
                zip(primes, plaus, strict=True),
                key=lambda pp: (len(pp[0]), -(pp[1] or 0.0), sorted(map(str, pp[0]))),
            )
            # Conditions every path shares are stated once (Sleeper: "with … plus any one of").
            shared: Term = frozenset.intersection(*primes) if len(primes) > 1 else frozenset()
            entries.append(
                {
                    "team_id": t.team_id,
                    "goal": goal,
                    "shared": _render_term(shared, t, by_id, remaining),
                    "paths": [
                        {
                            "conditions": _render_term(p - shared, t, by_id, remaining),
                            "plausibility": pl,
                            "long_shot": pl is not None and pl < LONG_SHOT_THRESHOLD,
                            "_term": p,
                        }
                        for p, pl in ranked
                    ],
                }
            )
    return entries


def strip_terms(entries: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    """Drop the internal ``_term`` keys before serializing."""
    if entries is None:
        return None
    return [
        {**e, "paths": [{k: v for k, v in p.items() if k != "_term"} for p in e["paths"]]}
        for e in entries
    ]


def score_distribution(weekly_scores: list[float]) -> tuple[float, float] | None:
    """(mean, SD) of the season's counted team-week scores; ``None`` with too few weeks."""
    if len(weekly_scores) < 4:
        return None
    mu = sum(weekly_scores) / len(weekly_scores)
    var = sum((s - mu) ** 2 for s in weekly_scores) / (len(weekly_scores) - 1)
    return round(mu, 2), round(math.sqrt(var), 2)
