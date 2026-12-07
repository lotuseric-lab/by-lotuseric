# By LOTUSERIC — Autonomous Quant AI

An isolated research and paper/demo-trading workspace inside the existing `by-lotuseric` repository.

## Safety status

- Default mode: `paper`
- Live trading: hard-disabled in this bootstrap
- Exchange: OKX USDT-margined perpetual swaps only
- Market universe: all live USDT-settled SWAP instruments returned by OKX
- Candle feed: confirmed candles only, returned oldest-first
- Order placement: not implemented in this phase
- AI agents: bounded role contracts only; no autonomous code execution
- Supabase: namespaced schema proposal only; not applied automatically

This is a foundation, not a profitable or production-ready trading system.

## Architecture

- `app/core`: configuration, fail-closed safety, deterministic pre-trade risk policy
- `app/services/okx_market_data.py`: public, read-only OKX market-data client
- `app/services/strategy_registry.py`: local strategy metadata registry
- `app/agents/roles.py`: six agent role contracts
- `validation/gates.py`: seven deterministic validation gates
- `database/schema_v1.sql`: proposed isolated Supabase schema with RLS enabled
- `tests/`: safety, risk, and validation tests

## Run in GitHub Codespaces

```bash
cd autonomous-quant-ai
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest -q
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

Open port 8002 in Codespaces. The existing application and its port are not changed.

## API

- `GET /health`
- `GET /api/v1/status`
- `GET /api/v1/agents`
- `GET /api/v1/market/instruments`
- `GET /api/v1/market/candles/{inst_id}`
- `GET /api/v1/strategies`

## Validation gates

1. No look-ahead: feature timestamps cannot exceed decision timestamps.
2. At least 100 completed trades.
3. Positive net return after doubling fees and slippage.
4. Unseen-sample Sharpe of at least 0.5.
5. At least five profitable windows out of six walk-forward windows.
6. t-statistic greater than 3.
7. Deflated Sharpe probability of at least 0.95.

The gate evaluator consumes evidence; it does not yet generate backtests or calculate all statistical evidence itself. Those engines are subsequent implementation work.

## Risk defaults

- Maximum order notional: 25 USDT
- Maximum leverage: 5x
- Maximum trades per UTC day: 4
- Daily loss stop: 2%
- Emergency kill switch blocks all orders

These are initial guardrails, not proof that a strategy is safe. Order submission is disabled.

## Next phases

1. Verify the environment and public OKX market data in Codespaces.
2. Add durable data ingestion and reviewed namespaced Supabase migrations.
3. Implement deterministic backtesting and cost models.
4. Connect backtest outputs to the seven validation gates.
5. Add human-reviewed AI research workflows.
6. Add paper trading and operational monitoring.
7. Only after explicit approval, implement OKX Demo order execution.

Never put API secrets in source files, prompts, logs, or GitHub commits.

## Historical backtesting engine

The first deterministic simulator is in `backtesting/engine.py`.

- Signals are observed at candle close and can execute no earlier than the next candle open.
- One position is held at a time; a contrary or flat signal closes the current position.
- Entry and exit fees and slippage are charged.
- OHLC consistency, unique increasing timestamps, positive finite prices, and signal values are validated.
- Reports include equity curve, net return, max drawdown, annualized Sharpe, trade count, win rate, profit factor, and fees.
- `POST /api/v1/backtest/run` accepts a bounded candle and signal payload for offline simulation.
- `POST /api/v1/backtest/ema-crossover` runs a simple EMA 9/21 research baseline; it is an example, not a claim of profitability.

Important omissions: perpetual funding payments, exchange-specific contract multipliers, liquidation/margin mechanics, partial fills, order-book impact, and borrow/availability constraints are not yet modelled. Do not interpret the simulator as a production execution replica. A signal vector is supplied by the caller; strategy generation is a separate next phase.

## Bounded strategy discovery (research only)

`POST /api/v1/research/discover-ema` evaluates a small, caller-supplied EMA parameter grid. It ranks candidates on an earlier chronological training segment and evaluates the selected candidate once on a later holdout segment. The grid is capped at 50 valid parameter pairs. It does not promote candidates, write to the strategy registry, or place orders.

This is an initial research harness, not the complete autonomous AI strategy-evolution system. A single holdout can still be overfit through repeated experimentation. Proper nested walk-forward evaluation, funding and contract modelling, statistical significance, and independent review are still required before a candidate can pass the project's validation policy.


## Multi-factor indicator research signals

`POST /api/v1/research/multi-factor-signals` produces deterministic long/short/flat research signals from closed OHLCV candles using EMA trend, RSI, Stochastic %K/%D, ATR percentage, and a prior-volume average. Defaults are EMA 9/21, RSI 14, Stochastic 9/3 (with %D 3), ATR 14, and volume lookback 20. The volume baseline is shifted by one candle so the current candle's volume is compared with earlier observations only.

The endpoint returns signals and counts only. It does not backtest, approve, or execute them. Use the next-open backtest engine for simulation. Funding, contract multipliers, liquidation, and walk-forward robustness remain outstanding. A research signal is not a trade instruction.
