from app.core.risk_policy import check_pre_trade


def test_valid_order_passes():
    result = check_pre_trade(
        order_notional_usdt=25,
        leverage=5,
        trades_today=0,
        daily_loss_fraction=0.0,
        kill_switch_active=False,
    )
    assert result.allowed is True


def test_kill_switch_blocks_order():
    result = check_pre_trade(
        order_notional_usdt=10,
        leverage=2,
        trades_today=0,
        daily_loss_fraction=0.0,
        kill_switch_active=True,
    )
    assert result.allowed is False


def test_daily_loss_limit_blocks_order():
    result = check_pre_trade(
        order_notional_usdt=10,
        leverage=2,
        trades_today=0,
        daily_loss_fraction=0.02,
        kill_switch_active=False,
    )
    assert result.allowed is False
