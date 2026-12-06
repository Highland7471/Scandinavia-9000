"""Track rolling thermostat heating durations."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
import logging
import math
from typing import Any

from .const import LEGACY_HEATING_HISTORY_HOURS

_LOGGER = logging.getLogger(__name__)


VALID_ACTIONS = frozenset({"idle", "heating"})
MAX_GAP_SECONDS = 5 * 60


@dataclass(frozen=True)
class HeatingMetrics:
    """Heating time and measured coverage for one thermostat."""

    heating_seconds: float
    coverage_seconds: float
    heating_fraction: float


@dataclass
class _EntityHistory:
    observed_since: float
    action: str | None
    action_since: float | None
    intervals: list[tuple[float, float]] = field(default_factory=list)
    gaps: list[tuple[float, float]] = field(default_factory=list)
    gap_since: float | None = None


class HeatingHistory:
    """Keep enough state transitions to calculate a rolling heating share."""

    def __init__(self, window_seconds: float) -> None:
        self.window_seconds = window_seconds
        self._entities: dict[str, _EntityHistory] = {}
        self._saved_at: float | None = None

    def restore(self, data: Any) -> None:
        """Restore persisted intervals, ignoring malformed individual records."""
        if not isinstance(data, dict):
            return
        saved_at = self._number(data.get("saved_at"))
        raw_entities = data.get("entities")
        if saved_at is None or not isinstance(raw_entities, dict):
            return
        retained_seconds = self._number(data.get("window_seconds"))
        if retained_seconds is None or retained_seconds <= 0:
            retained_seconds = LEGACY_HEATING_HISTORY_HOURS * 3600
        self._saved_at = saved_at
        for entity_id, raw in raw_entities.items():
            if not isinstance(entity_id, str) or not isinstance(raw, dict):
                continue
            observed_since = self._number(raw.get("observed_since"))
            action = raw.get("action")
            action_since = self._number(raw.get("action_since"))
            if (
                observed_since is None
                or (action is not None and action not in VALID_ACTIONS)
                or (action == "heating" and action_since is None)
            ):
                continue
            intervals: list[tuple[float, float]] = []
            raw_intervals = raw.get("intervals", [])
            if isinstance(raw_intervals, list):
                for interval in raw_intervals:
                    if not isinstance(interval, list) or len(interval) != 2:
                        continue
                    start, end = self._number(interval[0]), self._number(interval[1])
                    if start is not None and end is not None and end >= start:
                        intervals.append((start, end))
            gaps: list[tuple[float, float]] = []
            raw_gaps = raw.get("gaps", [])
            if not isinstance(raw_gaps, list):
                _LOGGER.warning("Ignoring invalid heating history gaps for %s", entity_id)
                continue
            for gap in raw_gaps:
                if not isinstance(gap, list) or len(gap) != 2:
                    break
                start, end = self._number(gap[0]), self._number(gap[1])
                if (start is None or end is None or end < start
                        or end - start > MAX_GAP_SECONDS
                        or (gaps and start < gaps[-1][1])):
                    break
                gaps.append((start, end))
            else:
                gap_since = self._number(raw.get("gap_since"))
                if action is None and gap_since is None:
                    gap_since = observed_since
                self._entities[entity_id] = _EntityHistory(
                    max(observed_since, saved_at - retained_seconds),
                    action,
                    action_since if action == "heating" else None,
                    intervals,
                    gaps,
                    gap_since if action is None else None,
                )
                continue
            _LOGGER.warning("Ignoring invalid heating history gaps for %s", entity_id)

    def initialize(self, entity_id: str, action: str | None, now: float) -> None:
        """Reconcile the stored action with the thermostat's current state."""
        action = action if action in VALID_ACTIONS else None
        history = self._entities.get(entity_id)
        if history is None:
            self._entities[entity_id] = _EntityHistory(
                now, action, now if action == "heating" else None,
                gap_since=now if action is None else None,
            )
            return
        if action == history.action and action is not None:
            return
        if history.action is None:
            self.record(entity_id, action, now)
            return
        self._close_heating(history, min(now, self._saved_at or now))
        history.observed_since = now
        history.gaps.clear()
        history.action = action
        history.action_since = now if action == "heating" else None
        history.gap_since = now if action is None else None

    def import_observations(
        self,
        entity_id: str,
        observations: Iterable[tuple[float, str | None]],
        now: float,
    ) -> bool:
        """Import Recorder observations when they improve stored coverage."""
        existing = self.metrics(entity_id, now, require_full_window=False)
        candidate = HeatingHistory(self.window_seconds)
        start = now - self.window_seconds
        previous_timestamp: float | None = None
        imported = False
        obs_list = list(observations)

        for raw_timestamp, action in sorted(obs_list, key=lambda item: item[0]):
            timestamp = self._number(raw_timestamp)
            if timestamp is None:
                continue
            timestamp = max(start, min(now, timestamp))
            if previous_timestamp is not None:
                timestamp = max(previous_timestamp, timestamp)

            if not imported:
                # Initialize with None to force first observation to be treated as a transition
                candidate._entities[entity_id] = _EntityHistory(
                    observed_since=timestamp,
                    action=None,
                    action_since=None,
                    gap_since=timestamp,
                )
                imported = True

            # Always record each observation to properly capture transitions
            candidate.record(entity_id, action, timestamp)
            previous_timestamp = timestamp

        if not imported:
            return False
        imported_metrics = candidate.metrics(
            entity_id, now, require_full_window=False
        )
        if imported_metrics is None or (
            existing is not None
            and imported_metrics.coverage_seconds < existing.coverage_seconds
        ):
            return False

        _LOGGER.debug(
            "Imported heating history for %s: %d observations, "
            "coverage %.1f h, heating %.1f h (%.1f%%)",
            entity_id,
            len(obs_list),
            imported_metrics.coverage_seconds / 3600,
            imported_metrics.heating_seconds / 3600,
            imported_metrics.heating_fraction * 100,
        )

        self._entities[entity_id] = candidate._entities[entity_id]
        return True

    def record(self, entity_id: str, action: str | None, now: float) -> bool:
        """Record an action change; return whether the history changed."""
        action = action if action in VALID_ACTIONS else None
        history = self._entities.get(entity_id)
        if history is None:
            self.initialize(entity_id, action, now)
            return True
        if action == history.action:
            return False
        self._close_heating(history, now)
        if action is None:
            history.gap_since = now
        elif history.action is None:
            gap_since = history.gap_since
            if gap_since is not None and 0 <= now - gap_since <= MAX_GAP_SECONDS:
                history.gaps.append((gap_since, now))
            else:
                history.observed_since = now
                history.gaps.clear()
            history.gap_since = None
        history.action = action
        history.action_since = now if action == "heating" else None
        return True

    def metrics(
        self, entity_id: str, now: float, *, require_full_window: bool = True,
        window_seconds: float | None = None,
    ) -> HeatingMetrics | None:
        """Return metrics only when the action has been observable for the window."""
        window = self.window_seconds if window_seconds is None else window_seconds
        if not 0 < window <= self.window_seconds:
            raise ValueError("Requested history window exceeds retained history")
        history = self._entities.get(entity_id)
        if history is None or history.action not in VALID_ACTIONS:
            return None
        start = max(now - window, history.observed_since)
        elapsed = now - start
        if elapsed <= 0 or (require_full_window and elapsed < window):
            return None
        missing = sum(
            max(0.0, min(end, now) - max(begin, start))
            for begin, end in history.gaps
        )
        coverage = elapsed - missing
        if coverage <= 0:
            return None
        heating = sum(
            max(0.0, min(end, now) - max(begin, start))
            for begin, end in history.intervals
        )
        if history.action == "heating" and history.action_since is not None:
            heating += max(0.0, now - max(history.action_since, start))
        heating = min(heating, coverage)
        return HeatingMetrics(heating, coverage, heating / coverage)

    def prune(self, now: float) -> None:
        """Discard completed intervals outside the rolling window."""
        cutoff = now - self.window_seconds
        for history in self._entities.values():
            history.intervals = [
                (start, end) for start, end in history.intervals if end > cutoff
            ]
            history.gaps = [
                (start, end) for start, end in history.gaps if end > cutoff
            ]

    def as_storage(self, now: float) -> dict[str, Any]:
        """Return a JSON-serializable snapshot for Home Assistant Store."""
        self.prune(now)
        self._saved_at = now
        return {
            "saved_at": now,
            "window_seconds": self.window_seconds,
            "entities": {
                entity_id: {
                    "observed_since": history.observed_since,
                    "action": history.action,
                    "action_since": history.action_since,
                    "intervals": [list(interval) for interval in history.intervals],
                    "gaps": [list(gap) for gap in history.gaps],
                    "gap_since": history.gap_since,
                }
                for entity_id, history in self._entities.items()
            },
        }

    @staticmethod
    def _close_heating(history: _EntityHistory, end: float) -> None:
        if history.action == "heating" and history.action_since is not None:
            if end > history.action_since:
                history.intervals.append((history.action_since, end))
            history.action_since = None

    @staticmethod
    def _number(value: Any) -> float | None:
        if isinstance(value, bool):
            return None
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            return None
        return number if math.isfinite(number) else None
