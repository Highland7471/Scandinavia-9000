"""Track observed alarm transitions without treating unknown states as clear."""

from datetime import datetime
from typing import Any


class AlarmHistory:
    """Keep the ten most recent confirmed alarm clearances."""

    def __init__(self) -> None:
        self.states: dict[int, bool | None] = {}
        self.active: dict[int, str | None] = {}
        self.recent: list[dict[str, Any]] = []

    def observe(self, address: int, state: bool | None, timestamp: datetime) -> bool:
        previous = self.states.get(address)
        if address in self.states and previous is state:
            return False
        self.states[address] = state
        if state is None:
            self.active.pop(address, None)
        elif state:
            self.active[address] = timestamp.isoformat() if previous is False else None
        else:
            if previous is True:
                self.recent.append({
                    "address": address,
                    "started": self.active.get(address),
                    "cleared": timestamp.isoformat(),
                })
                self.recent.sort(
                    key=lambda item: datetime.fromisoformat(item["cleared"]).timestamp(),
                    reverse=True,
                )
                self.recent = self.recent[:10]
            self.active.pop(address, None)
        return True

    def merge_recent(self, events: list[dict[str, Any]]) -> None:
        """Merge persisted clearances and avoid duplicates from Recorder."""
        combined: list[tuple[int, float, dict[str, Any]]] = []
        for event in [*events, *self.recent]:
            if (
                isinstance(event, dict)
                and isinstance(event.get("address"), int)
                and isinstance(event.get("cleared"), str)
                and (event.get("started") is None or isinstance(event["started"], str))
            ):
                try:
                    cleared = datetime.fromisoformat(event["cleared"])
                    if cleared.tzinfo is None:
                        continue
                except ValueError:
                    continue
                timestamp = cleared.timestamp()
                # Recorder and the Modbus listener timestamp the same transition separately.
                if any(
                    address == event["address"] and abs(existing - timestamp) < 5
                    for address, existing, _ in combined
                ):
                    continue
                combined.append((event["address"], timestamp, event))
        self.recent = sorted(
            (event for _, _, event in combined),
            key=lambda event: datetime.fromisoformat(event["cleared"]).timestamp(),
            reverse=True,
        )[:10]
