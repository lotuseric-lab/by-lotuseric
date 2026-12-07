from dataclasses import dataclass


@dataclass(frozen=True)
class AgentRole:
    key: str
    purpose: str
    allowed_actions: tuple[str, ...]
    prohibited_actions: tuple[str, ...]


AGENT_ROLES = (
    AgentRole(
        "orchestrator",
        "Schedule research tasks and coordinate handoffs.",
        ("read_research_records", "create_research_task", "summarize_results"),
        ("place_orders", "change_risk_limits", "approve_own_strategy"),
    ),
    AgentRole(
        "alpha_researcher",
        "Propose falsifiable strategy hypotheses from approved datasets.",
        ("read_market_data", "write_hypothesis"),
        ("place_orders", "edit_risk_limits", "approve_strategy"),
    ),
    AgentRole(
        "quant_developer",
        "Implement a proposed strategy in the isolated strategy sandbox.",
        ("read_hypothesis", "write_strategy_candidate", "run_unit_tests"),
        ("place_orders", "access_exchange_secrets", "approve_strategy"),
    ),
    AgentRole(
        "validator",
        "Run deterministic validation gates and record pass/fail evidence.",
        ("read_candidate", "run_backtests", "write_validation_result"),
        ("edit_candidate", "place_orders", "override_failed_gate"),
    ),
    AgentRole(
        "risk_officer",
        "Evaluate portfolio and strategy risk against fixed operator limits.",
        ("read_risk_metrics", "flag_risk_breach", "recommend_rejection"),
        ("change_hard_limits", "place_orders", "approve_live_trading"),
    ),
    AgentRole(
        "ops_monitor",
        "Monitor data freshness, service health, and emergency-stop state.",
        ("read_health", "raise_alert", "request_safe_shutdown"),
        ("place_orders", "change_strategy", "disable_kill_switch"),
    ),
)


def public_agent_catalog() -> list[dict[str, object]]:
    return [
        {
            "key": role.key,
            "purpose": role.purpose,
            "allowed_actions": list(role.allowed_actions),
            "prohibited_actions": list(role.prohibited_actions),
        }
        for role in AGENT_ROLES
    ]
