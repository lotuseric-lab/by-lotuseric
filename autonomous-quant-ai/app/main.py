from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
import pandas as pd

from backtesting.engine import BacktestConfig, run_backtest
from backtesting.signals import ema_crossover_signals
from backtesting.discovery import discover_ema_candidate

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
async def instruments() -> list[dict[str, object]]:
    try:
        return await market_data.instruments()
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


class BacktestCandle(BaseModel):
    timestamp: str
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)


class BacktestRequest(BaseModel):
    candles: list[BacktestCandle] = Field(min_length=3, max_length=5000)
    signals: list[int] = Field(min_length=3, max_length=5000)
    initial_equity: float = Field(default=1000.0, gt=0)
    position_fraction: float = Field(default=0.10, gt=0, le=1)
    leverage: float = Field(default=1.0, gt=0, le=5)
    fee_bps_per_side: float = Field(default=5.0, ge=0)
    slippage_bps_per_side: float = Field(default=2.0, ge=0)
    bars_per_year: int = Field(default=365 * 24 * 12, gt=0)


@app.post("/api/v1/backtest/run")
async def run_historical_backtest(request: BacktestRequest) -> dict[str, object]:
    """Run an offline simulation; this endpoint cannot submit exchange orders."""
    if len(request.candles) != len(request.signals):
        raise HTTPException(status_code=422, detail="One signal is required for each candle.")
    try:
        frame = pd.DataFrame([candle.model_dump() for candle in request.candles])
        config = BacktestConfig(
            initial_equity=request.initial_equity,
            position_fraction=request.position_fraction,
            leverage=request.leverage,
            fee_bps_per_side=request.fee_bps_per_side,
            slippage_bps_per_side=request.slippage_bps_per_side,
            bars_per_year=request.bars_per_year,
        )
        return run_backtest(frame, request.signals, config).to_dict()
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class EMABacktestRequest(BaseModel):
    candles: list[BacktestCandle] = Field(min_length=3, max_length=5000)
    fast_period: int = Field(default=9, ge=2, le=200)
    slow_period: int = Field(default=21, ge=3, le=500)
    initial_equity: float = Field(default=1000.0, gt=0)
    position_fraction: float = Field(default=0.10, gt=0, le=1)
    leverage: float = Field(default=1.0, gt=0, le=5)
    fee_bps_per_side: float = Field(default=5.0, ge=0)
    slippage_bps_per_side: float = Field(default=2.0, ge=0)
    bars_per_year: int = Field(default=365 * 24 * 12, gt=0)


@app.post("/api/v1/backtest/ema-crossover")
async def run_ema_crossover_backtest(request: EMABacktestRequest) -> dict[str, object]:
    """Research-only EMA baseline; it does not submit orders or imply profitability."""
    if request.fast_period >= request.slow_period:
        raise HTTPException(status_code=422, detail="fast_period must be smaller than slow_period.")
    try:
        frame = pd.DataFrame([candle.model_dump() for candle in request.candles])
        signals = ema_crossover_signals(
            frame, fast_period=request.fast_period, slow_period=request.slow_period
        )
        config = BacktestConfig(
            initial_equity=request.initial_equity,
            position_fraction=request.position_fraction,
            leverage=request.leverage,
            fee_bps_per_side=request.fee_bps_per_side,
            slippage_bps_per_side=request.slippage_bps_per_side,
            bars_per_year=request.bars_per_year,
        )
        result = run_backtest(frame, signals, config).to_dict()
        result["strategy"] = "ema_crossover_baseline"
        result["fast_period"] = request.fast_period
        result["slow_period"] = request.slow_period
        return result
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class DiscoveryRequest(BaseModel):
    candles: list[BacktestCandle] = Field(min_length=60, max_length=5000)
    fast_periods: list[int] = Field(default_factory=lambda: [5, 7, 9, 12], min_length=1, max_length=10)
    slow_periods: list[int] = Field(default_factory=lambda: [18, 21, 26, 34], min_length=1, max_length=10)
    train_fraction: float = Field(default=0.70, ge=0.50, le=0.85)
    initial_equity: float = Field(default=1000.0, gt=0)
    position_fraction: float = Field(default=0.10, gt=0, le=1)
    leverage: float = Field(default=1.0, gt=0, le=5)
    fee_bps_per_side: float = Field(default=5.0, ge=0)
    slippage_bps_per_side: float = Field(default=2.0, ge=0)
    bars_per_year: int = Field(default=365 * 24 * 12, gt=0)


@app.post("/api/v1/research/discover-ema")
async def discover_ema_strategy(request: DiscoveryRequest) -> dict[str, object]:
    """Research-only bounded parameter search; it cannot approve or execute strategies."""
    try:
        frame = pd.DataFrame([candle.model_dump() for candle in request.candles])
        config = BacktestConfig(
            initial_equity=request.initial_equity,
            position_fraction=request.position_fraction,
            leverage=request.leverage,
            fee_bps_per_side=request.fee_bps_per_side,
            slippage_bps_per_side=request.slippage_bps_per_side,
            bars_per_year=request.bars_per_year,
        )
        report = discover_ema_candidate(
            frame,
            fast_periods=tuple(request.fast_periods),
            slow_periods=tuple(request.slow_periods),
            train_fraction=request.train_fraction,
            config=config,
        )
        return report.to_dict()
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


from backtesting.multi_factor import multi_factor_signals


class MultiFactorResearchRequest(BaseModel):
    candles: list[BacktestCandle] = Field(min_length=100, max_length=5000)
    volumes: list[float] = Field(min_length=100, max_length=5000)
    fast_ema: int = Field(default=9, ge=2, le=200)
    slow_ema: int = Field(default=21, ge=3, le=500)
    rsi_period: int = Field(default=14, ge=2, le=100)
    stoch_period: int = Field(default=9, ge=2, le=100)
    stoch_smooth: int = Field(default=3, ge=2, le=20)
    atr_period: int = Field(default=14, ge=2, le=100)
    volume_period: int = Field(default=20, ge=2, le=200)
    min_atr_pct: float = Field(default=0.0012, ge=0, le=0.2)
    min_volume_ratio: float = Field(default=0.80, ge=0, le=20)


@app.post("/api/v1/research/multi-factor-signals")
async def research_multi_factor_signals(request: MultiFactorResearchRequest) -> dict[str, object]:
    """Return deterministic closed-candle research signals; never submits orders."""
    if len(request.candles) != len(request.volumes):
        raise HTTPException(status_code=422, detail="One volume value is required for each candle.")
    try:
        frame = pd.DataFrame([candle.model_dump() for candle in request.candles])
        frame["volume"] = request.volumes
        signals = multi_factor_signals(
            frame,
            fast_ema=request.fast_ema,
            slow_ema=request.slow_ema,
            rsi_period=request.rsi_period,
            stoch_period=request.stoch_period,
            stoch_smooth=request.stoch_smooth,
            atr_period=request.atr_period,
            volume_period=request.volume_period,
            min_atr_pct=request.min_atr_pct,
            min_volume_ratio=request.min_volume_ratio,
        )
        return {
            "strategy": "ema_rsi_stochastic_atr_volume_research",
            "signal_count": len(signals),
            "long_count": signals.count(1),
            "short_count": signals.count(-1),
            "flat_count": signals.count(0),
            "signals": signals,
            "execution": "disabled; signals use closed candles and require next-open simulation",
        }
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
