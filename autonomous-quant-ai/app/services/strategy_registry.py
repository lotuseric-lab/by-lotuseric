from typing import Any


class StrategyRegistry:
    """In-memory bootstrap registry; persistence is added after DB isolation review."""

    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    def list(self) -> list[dict[str, Any]]:
        return list(self._items.values())

    def add_candidate(self, strategy_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if strategy_id in self._items:
            raise ValueError("Strategy ID already exists.")
        record = {
            "strategy_id": strategy_id,
            "status": "candidate",
            "approved_for_execution": False,
            **payload,
        }
        self._items[strategy_id] = record
        return record


registry = StrategyRegistry()
