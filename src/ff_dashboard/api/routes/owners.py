"""Owners / managers endpoints (career, seasons, trajectory, rivalries)."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter
from ff_pipeline.api._meta import build_meta
from ff_pipeline.api.errors import not_found
from ff_pipeline.repository.queries import get_owner

from ff_dashboard.analytics.aggregation import owner_season_ids, partial_note
from ff_dashboard.analytics.commissioners import commissioner_history
from ff_dashboard.analytics.common import require_league
from ff_dashboard.analytics.head_to_head import pairwise_record, rivalry_matrix
from ff_dashboard.analytics.owner_story import owner_story
from ff_dashboard.analytics.owners import (
    list_owners_career,
    owner_career,
    owner_seasons,
    owner_trajectory,
)
from ff_dashboard.api.deps import CacheDep, SessionDep  # noqa: TC001 — runtime dep for FastAPI
from ff_dashboard.api.schemas import (
    CommissionerTerm,
    Envelope,
    HeadToHead,
    OwnerCareer,
    OwnerSeasons,
    OwnersList,
    OwnerStory,
    OwnerTrajectory,
    RivalryMatrix,
)

router = APIRouter(tags=["owners"])


@router.get("/v1/owners", response_model=Envelope[OwnersList])
def list_owners(session: SessionDep, cache: CacheDep) -> Envelope[OwnersList]:
    require_league(session)
    rows = cache.get_or_compute(session, "owners_career", lambda: list_owners_career(session))
    careers = [OwnerCareer(**c) for c in rows]
    return Envelope(
        data=OwnersList(owners=careers, aggregation_note=partial_note(session)),
        meta=build_meta(session),
    )


# Declared before /v1/owners/{owner_id} — but {owner_id} is an int path param,
# so "rivalry-matrix" never matches it; the explicit order is just clarity.
@router.get("/v1/owners/rivalry-matrix", response_model=Envelope[RivalryMatrix])
def get_rivalry_matrix(session: SessionDep, cache: CacheDep) -> Envelope[RivalryMatrix]:
    require_league(session)
    matrix = cache.get_or_compute(session, "rivalry_matrix", lambda: rivalry_matrix(session))
    data = {**matrix, "aggregation_note": partial_note(session)}
    return Envelope(data=RivalryMatrix(**data), meta=build_meta(session))


@router.get("/v1/owners/{owner_id}", response_model=Envelope[OwnerCareer])
def get_owner_career(owner_id: int, session: SessionDep, cache: CacheDep) -> Envelope[OwnerCareer]:
    data = cache.get_or_compute(
        session, f"owner_career:{owner_id}", lambda: owner_career(session, owner_id)
    )
    if data is None:
        raise not_found(f"No owner with id {owner_id}")
    all_terms = commissioner_history(session)
    owner_terms = [CommissionerTerm(**asdict(t)) for t in all_terms if t.owner_id == owner_id]
    return Envelope(
        data=OwnerCareer(**data, commissioner_terms=owner_terms),
        meta=build_meta(session),
    )


@router.get("/v1/owners/{owner_id}/seasons", response_model=Envelope[OwnerSeasons])
def get_owner_seasons(
    owner_id: int, session: SessionDep, cache: CacheDep
) -> Envelope[OwnerSeasons]:
    rows = cache.get_or_compute(
        session, f"owner_seasons:{owner_id}", lambda: owner_seasons(session, owner_id)
    )
    if rows is None:
        raise not_found(f"No owner with id {owner_id}")
    owner = get_owner(session, owner_id)
    return Envelope(
        data=OwnerSeasons(
            owner_id=owner_id,
            display_name=owner.display_name if owner else None,
            seasons=rows,
            aggregation_note=partial_note(session, owner_season_ids(session, owner_id)),
        ),
        meta=build_meta(session),
    )


@router.get("/v1/owners/{owner_id}/story", response_model=Envelope[OwnerStory])
def get_owner_story(owner_id: int, session: SessionDep, cache: CacheDep) -> Envelope[OwnerStory]:
    data = cache.get_or_compute(
        session, f"owner_story:{owner_id}", lambda: owner_story(session, owner_id)
    )
    if data is None:
        raise not_found(f"No owner with id {owner_id}")
    note = partial_note(session, owner_season_ids(session, owner_id))
    # A copy: the cached dict is shared across requests.
    return Envelope(data=OwnerStory(**{**data, "aggregation_note": note}), meta=build_meta(session))


@router.get("/v1/owners/{owner_id}/trajectory", response_model=Envelope[OwnerTrajectory])
def get_owner_trajectory(
    owner_id: int, session: SessionDep, cache: CacheDep
) -> Envelope[OwnerTrajectory]:
    points = cache.get_or_compute(
        session, f"owner_trajectory:{owner_id}", lambda: owner_trajectory(session, owner_id)
    )
    if points is None:
        raise not_found(f"No owner with id {owner_id}")
    owner = get_owner(session, owner_id)
    return Envelope(
        data=OwnerTrajectory(
            owner_id=owner_id,
            display_name=owner.display_name if owner else None,
            points=points,
            aggregation_note=partial_note(session, owner_season_ids(session, owner_id)),
        ),
        meta=build_meta(session),
    )


@router.get(
    "/v1/owners/{owner_id}/head-to-head/{other_owner_id}",
    response_model=Envelope[HeadToHead],
)
def get_head_to_head(
    owner_id: int, other_owner_id: int, session: SessionDep, cache: CacheDep
) -> Envelope[HeadToHead]:
    if get_owner(session, owner_id) is None:
        raise not_found(f"No owner with id {owner_id}")
    if get_owner(session, other_owner_id) is None:
        raise not_found(f"No owner with id {other_owner_id}")
    record = cache.get_or_compute(
        session,
        f"head_to_head:{owner_id}:{other_owner_id}",
        lambda: pairwise_record(session, owner_id, other_owner_id),
    )
    # Seasons both managers played: where their meetings can come from.
    shared = owner_season_ids(session, owner_id) & owner_season_ids(session, other_owner_id)
    # A copy: the cached dict is shared across requests.
    data = {**record, "aggregation_note": partial_note(session, shared)}
    return Envelope(data=HeadToHead(**data), meta=build_meta(session))
