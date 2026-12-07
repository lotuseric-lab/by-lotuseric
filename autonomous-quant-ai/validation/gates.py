from dataclasses import dataclass
from datetime import datetime
from typing import Sequence


@dataclass(frozen=True)
class ValidationEvidence:
    # Each pair is (latest timestamp used by features, decision timestamp).
    feature_decision_timestamps: Sequence[tuple[datetime, datetime]]
    trade_count: int
    net_return_after_2x_costs: float
    unseen_sample_sharpe: float
    walk_forward_returns: Sequence[float]
    t_statistic: float
    deflated_sharpe_probability: float


@dataclass(frozen=True)
class GateResult:
    key: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class ValidationReport:
    passed: bool
    gates: tuple[GateResult, ...]

    @property
    def passed_count(self) -> int:
        return sum(gate.passed for gate in self.gates)


def evaluate_strategy(evidence: ValidationEvidence) -> ValidationReport:
    """Evaluate the seven paper-defined gates; missing evidence fails closed."""
    timestamps = evidence.feature_decision_timestamps
    no_lookahead = bool(timestamps) and all(
        feature_time <= decision_time for feature_time, decision_time in timestamps
    )

    windows = tuple(evidence.walk_forward_returns)
    walk_forward_ok = len(windows) == 6 and sum(value > 0 for value in windows) >= 5

    gates = (
        GateResult(
            "no_lookahead",
            no_lookahead,
            "Feature timestamps must not exceed their decision timestamps."
        ),
        GateResult(
            "sample_size",
            evidence.trade_count >= 100,
            f"Observed {evidence.trade_count} trades; minimum is 100."
        ),
        GateResult(
            "cost_stress",
            evidence.net_return_after_2x_costs > 0,
            "Net return after doubling fees and slippage must remain positive."
        ),
        GateResult(
            "unseen_data",
            evidence.unseen_sample_sharpe >= 0.5,
            f"Unseen-sample Sharpe is {evidence.unseen_sample_sharpe:.4f}; minimum is 0.5."
        ),
        GateResult(
            "walk_forward",
            walk_forward_ok,
            f"{sum(value > 0 for value in windows)} of {len(windows)} windows are profitable; require 5 of 6."
        ),
        GateResult(
            "statistical_significance",
            evidence.t_statistic > 3.0,
            f"t-statistic is {evidence.t_statistic:.4f}; require greater than 3."
        ),
        GateResult(
            "deflated_sharpe",
            evidence.deflated_sharpe_probability >= 0.95,
            f"DSR probability is {evidence.deflated_sharpe_probability:.4f}; require at least 0.95."
        ),
    )
    return ValidationReport(passed=all(gate.passed for gate in gates), gates=gates)
