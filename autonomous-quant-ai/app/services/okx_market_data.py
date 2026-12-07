from typing import Any

import httpx

from app.core.config import settings


class OKXPublicMarketData:
    """Read-only public OKX API client. It has no credentials or order methods."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.okx_base_url).rstrip("/")

    async def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        timeout = httpx.Timeout(settings.request_timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{self.base_url}{path}", params=params)
            response.raise_for_status()
            payload = response.json()
        if payload.get("code") != "0":
            raise RuntimeError(f"OKX API error: {payload.get('code')} {payload.get('msg')}")
        return payload

    async def instruments(self) -> list[dict[str, Any]]:
        """Return every live USDT-settled perpetual swap returned by OKX."""
        payload = await self._get("/api/v5/public/instruments", {"instType": "SWAP"})
        return [
            item for item in payload.get("data", [])
            if item.get("settleCcy") == "USDT"
            and item.get("state") == "live"
            and str(item.get("instId", "")).endswith("-USDT-SWAP")
        ]

    async def candles(self, inst_id: str, *, bar: str = "5m", limit: int = 100) -> list[list[str]]:
        """Return confirmed candles oldest-first; exclude the forming candle."""
        if not inst_id.endswith("-USDT-SWAP"):
            raise ValueError("Only USDT-margined perpetual swap instruments are allowed.")
        safe_limit = max(1, min(limit, 300))
        payload = await self._get(
            "/api/v5/market/candles",
            {"instId": inst_id, "bar": bar, "limit": str(safe_limit)},
        )
        newest_first = payload.get("data", [])
        confirmed = [row for row in newest_first if len(row) > 8 and row[8] == "1"]
        return list(reversed(confirmed))
