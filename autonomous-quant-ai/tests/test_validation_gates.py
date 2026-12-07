from datetime import datetime, timezone

from validation.gates import ValidationEvidence, evaluate_strategy


def passing_evidence():
    now = datetime.now(timezone.utc)
    return ValidationEvidence(
        feature_decision_timestamps=[(now, now)],
        trade_count=120,
        net_return_after_2x_costs=0.08,
        unseen_sample_sharpe=0.72,
        walk_forward_returns=[0.02, 0.01, -0.01, 0.03, 0.02, 0.01],
        t_statistic=3.4,
        deflated_sharpe_probability=0.97,
    )


def test_all_seven_gates_pass_with_valid_evidence():
    report = evaluate_strategy(passing_evidence())
    assert report.passed is True
    assert report.passed_count == 7


def test_lookahead_fails_closed():
    evidence = passing_evidence()
    future = datetime(2030, 1, 1, tzinfo=timezone.utc)
    past = datetime(2029, 1, 1, tzinfo=timezone.utc)
    evidence = ValidationEvidence(
        feature_decision_timestamps=[(future, past)],
        trade_count=evidence.trade_count,
        net_return_after_2x_costs=evidence.net_return_after_2x_costs,
        unseen_sample_sharpe=evidence.unseen_sample_sharpe,
        walk_forward_returns=evidence.walk_forward_returns,
        t_statistic=evidence.t_statistic,
        deflated_sharpe_probability=evidence.deflated_sharpe_probability,
    )
    report = evaluate_strategy(evidence)
    assert report.passed is False
    assert report.gates[0].passed is False


def test_insufficient_sample_size_is_rejected():
    evidence = passing_evidence()
    evidence = ValidationEvidence(
        feature_decision_timestamps=evidence.feature_decision_timestamps,
        trade_count=99,
        net_return_after_2x_costs=evidence.net_return_after_2x_costs,
        unseen_sample_sharpe=evidence.unseen_sample_sharpe,
        walk_forward_returns=evidence.walk_forward_returns,
        t_statistic=evidence.t_statistic,
        deflated_sharpe_probability=evidence.deflated_sharpe_probability,
    )
    assert evaluate_strategy(evidence).passed is False
