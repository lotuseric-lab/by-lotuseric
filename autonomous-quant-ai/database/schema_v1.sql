-- PROPOSAL ONLY: review before applying to Supabase.
-- Namespaced aq_ tables avoid collisions with existing LOTUSERIC data.
-- This file is not executed automatically. RLS is enabled; no client policies are granted.

create table if not exists public.aq_strategy_hypotheses (
    id uuid primary key default gen_random_uuid(),
    hypothesis_key text not null unique,
    title text not null,
    strategy_family text not null,
    hypothesis jsonb not null,
    status text not null default 'proposed',
    created_at timestamptz not null default now()
);

create table if not exists public.aq_strategy_versions (
    id uuid primary key default gen_random_uuid(),
    hypothesis_id uuid references public.aq_strategy_hypotheses(id),
    version integer not null,
    source_hash text not null,
    parameters jsonb not null,
    status text not null default 'candidate',
    created_at timestamptz not null default now(),
    unique (hypothesis_id, version)
);

create table if not exists public.aq_validation_runs (
    id uuid primary key default gen_random_uuid(),
    strategy_version_id uuid not null references public.aq_strategy_versions(id),
    dataset_hash text not null,
    gate_results jsonb not null,
    passed boolean not null default false,
    created_at timestamptz not null default now()
);

create table if not exists public.aq_demo_trade_journal (
    id uuid primary key default gen_random_uuid(),
    strategy_version_id uuid references public.aq_strategy_versions(id),
    instrument_id text not null,
    side text not null check (side in ('long', 'short')),
    quantity numeric not null,
    entry_price numeric,
    exit_price numeric,
    realized_pnl numeric,
    fees numeric,
    status text not null default 'simulated',
    opened_at timestamptz not null default now(),
    closed_at timestamptz
);

create table if not exists public.aq_agent_runs (
    id uuid primary key default gen_random_uuid(),
    agent_key text not null,
    task_key text not null,
    status text not null,
    input_summary jsonb not null default '{}'::jsonb,
    output_summary jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

alter table public.aq_strategy_hypotheses enable row level security;
alter table public.aq_strategy_versions enable row level security;
alter table public.aq_validation_runs enable row level security;
alter table public.aq_demo_trade_journal enable row level security;
alter table public.aq_agent_runs enable row level security;

create index if not exists aq_strategy_versions_status_idx
    on public.aq_strategy_versions(status);
create index if not exists aq_validation_runs_strategy_idx
    on public.aq_validation_runs(strategy_version_id, created_at desc);
create index if not exists aq_demo_trade_journal_instrument_idx
    on public.aq_demo_trade_journal(instrument_id, opened_at desc);
