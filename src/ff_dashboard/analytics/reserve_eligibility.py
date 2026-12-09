"""Is a player parked in a reserve (IR) slot actually eligible for it?

A reserve slot accepts only players carrying a qualifying status. On Sleeper,
``IR`` always qualifies and the league's ``reserve_allow_*`` settings
(``seasons.settings_snapshot["settings"]``) switch the others on or off: Sus,
NA, DNR, COV, Out, Doubtful. NFL.com worked the same way (IR / SUS), but its
history pages never recorded the flag, so NFL.com seasons have no rules here.
Callers keep their old behavior for those seasons.

A player can legitimately sit in a reserve slot *without* a qualifying status.
An owner can leave a player there after he loses his IR status. Sleeper
then blocks the team's adds until he is moved, and that block is the point:
it locks the roster in place for the week. The slot placement is accurate,
so we label it a hold instead of calling it a data error.

The status checked is the Sleeper snapshot as of the week's kickoff (the
Wednesday capture). A change after that capture is not visible here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

#: Slots that are real injured-reserve slots (``IR_SLOTS`` also holds TAXI/NA).
RESERVE_SLOTS = frozenset({"RES", "IR", "IR2"})

#: Statuses that always qualify, whatever the settings say.
_ALWAYS_ELIGIBLE = frozenset({"IR", "PUP"})

#: Sleeper ``reserve_allow_*`` setting → the (upper-cased) status it allows.
_SETTING_STATUS = {
    "reserve_allow_sus": "SUS",
    "reserve_allow_na": "NA",
    "reserve_allow_dnr": "DNR",
    "reserve_allow_cov": "COV",
    "reserve_allow_out": "OUT",
    "reserve_allow_doubtful": "DOUBTFUL",
}

#: Badge text for a status. Short codes match the NFL.com-era IR / SUS flags.
_FLAG = {
    "IR": "IR",
    "PUP": "PUP",
    "SUS": "SUS",
    "NA": "NA",
    "DNR": "DNR",
    "COV": "COV",
    "OUT": "O",
    "DOUBTFUL": "D",
    "QUESTIONABLE": "Q",
}

#: Badge for a player held in a reserve slot without an eligible status.
HOLD_LABEL = "IR HOLD"


@dataclass(frozen=True)
class ReserveDesignation:
    """The reserve-slot verdict for one player-week.

    ``status`` is the Sleeper status at kickoff (``None`` = no designation,
    i.e. active). ``flag`` is its badge text.
    """

    status: str | None
    flag: str | None
    eligible: bool


def reserve_rules(settings_snapshot: Any) -> frozenset[str] | None:
    """The statuses a season's reserve slot accepts, or ``None`` when unknown.

    ``None`` for a season without Sleeper reserve settings (every NFL.com
    season), so callers can fall back to their pre-existing behavior."""
    if not isinstance(settings_snapshot, dict):
        return None
    settings = settings_snapshot.get("settings")
    if not isinstance(settings, dict) or not any(k in settings for k in _SETTING_STATUS):
        return None
    allowed = {status for key, status in _SETTING_STATUS.items() if settings.get(key)}
    return frozenset(_ALWAYS_ELIGIBLE | allowed)


def classify_reserve(
    *,
    roster_slot: str | None,
    rules: frozenset[str] | None,
    sleeper_status: str | None,
    has_snapshot: bool,
) -> ReserveDesignation | None:
    """Judge a reserve-slot player against the season's rules.

    ``None`` when there is nothing to judge: not a reserve slot, no rules
    (NFL.com season), or no Sleeper snapshot near kickoff (an honest gap,
    so we neither confirm nor dispute eligibility)."""
    if (roster_slot or "").upper() not in RESERVE_SLOTS:
        return None
    if rules is None or not has_snapshot:
        return None
    raw = (sleeper_status or "").strip()
    key = raw.upper() or None
    flag = _FLAG.get(key, raw) if key else None
    return ReserveDesignation(status=raw or None, flag=flag, eligible=key in rules)


def describe(designation: ReserveDesignation, *, injury_body: str | None) -> str:
    """The badge detail text for a reserve verdict."""
    where = f" ({injury_body})" if injury_body else ""
    if designation.eligible:
        return f"Reserve slot; eligible. Sleeper status at kickoff: {designation.status}{where}."
    shown = designation.status or "no designation (active)"
    return (
        f"Held in the reserve slot without an eligible status: Sleeper status at kickoff: "
        f"{shown}{where}. The placement is accurate. Sleeper blocks the team's adds "
        "until he is moved, so owners use this hold to lock the roster for the week."
    )


__all__ = [
    "HOLD_LABEL",
    "RESERVE_SLOTS",
    "ReserveDesignation",
    "classify_reserve",
    "describe",
    "reserve_rules",
]
