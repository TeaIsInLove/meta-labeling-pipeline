"""No-lookahead tests for the primary signal and the backtest that consumes it.

Prices here are FAKE: a seeded random walk and a hand-made path, not market data.
Rule tested: the signal at bar t may use closes up to t, and the position that earns
bar t's return may use closes up to t-1 only.
"""
import numpy as np
import pandas as pd
import pytest

from src.backtest import naive_backtest
from src.primary import ma_crossover

FAST, SLOW, N = 5, 12, 200


@pytest.fixture
def fake_close():
    steps = np.random.default_rng(7).normal(scale=0.01, size=N)
    return pd.Series(100 * np.exp(np.cumsum(steps)))


def test_signal_is_the_same_when_the_future_is_removed(fake_close):
    full = ma_crossover(fake_close, FAST, SLOW)
    assert set(full.iloc[SLOW - 1:]) == {-1.0, 1.0}  # both sides fire, so this can fail
    for k in range(1, N + 1):
        seen = ma_crossover(fake_close.iloc[:k], FAST, SLOW)
        pd.testing.assert_series_equal(seen, full.iloc[:k])


def test_backtest_is_the_same_when_the_future_is_removed(fake_close):
    pnl, equity = naive_backtest(fake_close, ma_crossover(fake_close, FAST, SLOW))
    for k in range(1, N + 1):
        seen = fake_close.iloc[:k]
        pnl_k, equity_k = naive_backtest(seen, ma_crossover(seen, FAST, SLOW))
        pd.testing.assert_series_equal(pnl_k, pnl.iloc[:k])
        pd.testing.assert_series_equal(equity_k, equity.iloc[:k])


def test_position_earning_a_bar_was_decided_before_that_bar(fake_close):
    pnl, _ = naive_backtest(fake_close, ma_crossover(fake_close, FAST, SLOW), cost_bps=0.0)
    for t in range(1, N):
        decided = ma_crossover(fake_close.iloc[:t], FAST, SLOW).iloc[-1]
        ret = fake_close.iloc[t] / fake_close.iloc[t - 1] - 1
        assert pnl.iloc[t] == pytest.approx(decided * ret, abs=1e-12), f"bar {t}"


def test_short_loses_on_the_jump_that_flips_the_signal():
    close = pd.Series([float(p) for p in range(120, 100, -1)] + [202.0])  # 101 -> 202
    side = ma_crossover(close, FAST, SLOW)
    assert (side.iloc[-2], side.iloc[-1]) == (-1.0, 1.0)
    pnl, _ = naive_backtest(close, side, cost_bps=0.0)
    assert pnl.iloc[-1] == pytest.approx(-1.0)  # short through a +100% bar
