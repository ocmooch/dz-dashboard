"""In-process memoization for analytics rollups.

Rollups (records book, rivalry matrix, owner careers) are stable between
pipeline runs and there is a single user, so a process-local dict is the right
cache. The key always includes the latest ``pipeline_run_id`` — when Phase 1
runs again the run id changes and every prior entry is naturally bypassed, so
invalidation is free and correct.

Requests run on a thread pool, so concurrent first hits on one key would each run the
same slow rollup (review L8: the Managers page timed out under load). A per-key lock makes
the later callers wait for the first result instead.

Stored on ``app.state.cache``; tests construct their own instance.
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Any, TypeVar

from ff_pipeline.repository.queries import latest_pipeline_run

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.orm import Session

T = TypeVar("T")


class AnalyticsCache:
    """Memoize values keyed by ``(latest_pipeline_run_id, name)``."""

    def __init__(self) -> None:
        self._store: dict[tuple[int | None, str], Any] = {}
        self._locks: dict[tuple[int | None, str], threading.RLock] = {}
        self._guard = threading.Lock()

    def get_or_compute(self, session: Session, name: str, compute: Callable[[], T]) -> T:
        run = latest_pipeline_run(session)
        run_id = run.run_id if run is not None else None
        key = (run_id, name)
        if key in self._store:
            return self._store[key]  # type: ignore[no-any-return]
        with self._guard:
            lock = self._locks.setdefault(key, threading.RLock())
        with lock:
            if key in self._store:  # computed by another request while this one waited
                return self._store[key]  # type: ignore[no-any-return]
            value = compute()
            self._store[key] = value
            return value

    def clear(self) -> None:
        self._store.clear()
        with self._guard:
            self._locks.clear()

    def __len__(self) -> int:
        return len(self._store)
