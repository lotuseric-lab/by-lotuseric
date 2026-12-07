from app.core.safety import order_submission_decision


def test_live_orders_are_always_blocked():
    decision = order_submission_decision(requested_mode="live")
    assert decision.allowed is False
    assert "disabled" in decision.reason.lower()


def test_demo_orders_are_not_enabled_in_bootstrap():
    decision = order_submission_decision(requested_mode="demo")
    assert decision.allowed is False
    assert "not implemented" in decision.reason.lower()


def test_paper_mode_does_not_submit_exchange_orders():
    decision = order_submission_decision(requested_mode="paper")
    assert decision.allowed is False
