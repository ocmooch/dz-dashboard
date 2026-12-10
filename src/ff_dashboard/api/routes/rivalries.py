"""Rivalries endpoints — league-wide insight bands for the ``/rivalries`` page."""

from __future__ import annotations

from fastapi import APIRouter
from ff_pipeline.api._meta import build_meta

from ff_dashboard.analytics.aggregation import partial_note
from ff_dashboard.analytics.common import require_league
from ff_dashboard.analytics.rivalries import rivalry_insights
from ff_dashboard.api.deps import CacheDep, SessionDep  # noqa: TC001 — runtime dep for FastAPI
from ff_dashboard.api.schemas import Envelope, RivalryInsights

router = APIRouter(tags=["rivalries"])


@router.get("/v1/rivalries/insights", response_model=Envelope[RivalryInsights])
def get_rivalry_insights(session: SessionDep, cache: CacheDep) -> Envelope[RivalryInsights]:
    require_league(session)
    bands = cache.get_or_compute(session, "rivalry_insights", lambda: rivalry_insights(session))
    data = {**bands, "aggregation_note": partial_note(session)}
    return Envelope(data=RivalryInsights(**data), meta=build_meta(session))
