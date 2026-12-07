# By LOTUSERIC — Autonomous Quant AI

An isolated research and paper/demo-trading workspace inside the existing `by-lotuseric` repository.

## Safety status

- Default mode: `paper`
- Live trading: hard-disabled in this bootstrap
- Exchange: OKX USDT-margined perpetual swaps only
- Order placement: not implemented in this phase
- AI agents: role contracts only; no autonomous code execution
- Supabase: schema is namespaced with `aq_` prefixes and is not applied automatically

This is a foundation, not a profitable or production-ready trading system.

## Architecture

- `app/core`: configuration and non-bypassable safety checks
- `app/services/okx_market_data.py`: public, read-only OKX market-data client
- `app/services/strategy_registry.py`: local strategy metadata registry
- `app/agents/roles.py`: six agent role contracts
- `database/schema_v1.sql`: proposed isolated Supabase schema
- `tests/`: safety and API tests

## Run in GitHub Codespaces

```bash
cd autonomous-quant-ai
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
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

## Next phases

1. Verify the environment and public OKX market data.
2. Add durable data ingestion and namespaced Supabase migrations.
3. Implement deterministic backtesting and cost models.
4. Implement the seven validation gates.
5. Add human-reviewed AI research workflows.
6. Add paper trading.
7. Only after explicit approval, implement OKX Demo order execution.

Never put API secrets in source files, prompts, logs, or GitHub commits.
