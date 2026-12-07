from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app.agents.roles import public_agent_catalog
from app.core.config import settings
from app.core.safety import assert_safe_configuration
from app.services.okx_market_data import OKXPublicMarketData
from app.services.strategy_registry import registry


@asynccontextmanager
async def lifespan(_: FastAPI):
    assert_safe_configuration()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Research and paper-trading foundation. Order placement is intentionally disabled.",
    lifespan=lifespan,
)

market_data = OKXPublicMarketData()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "autonomous-quant-ai"}


@app.get("/api/v1/status")
async def status() -> dict[str, object]:
    return {
        "app": settings.app_name,
        "environment": settings.app_env,
        "trading_mode": settings.trading_mode,
        "live_trading_enabled": False,
        "order_submission": "disabled",
        "exchange": "OKX",
        "market": "USDT-SWAP",
    }


@app.get("/api/v1/agents")
async def agents() -> list[dict[str, object]]:
    return public_agent_catalog()


@app.get("/api/v1/market/instruments")
async def instruments(limit: int = Query(default=100, ge=1, le=100)) -> list[dict[str, object]]:
    try:
        return await market_data.instruments(limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OKX market data unavailable: {exc}") from exc


@app.get("/api/v1/market/candles/{inst_id}")
async def candles(
    inst_id: str,
    bar: str = Query(default="5m"),
    limit: int = Query(default=100, ge=1, le=300),
) -> list[list[str]]:
    try:
        return await market_data.candles(inst_id, bar=bar, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OKX market data unavailable: {exc}") from exc


@app.get("/api/v1/strategies")
async def strategies() -> list[dict[str, object]]:
    return registry.list()
